// Package ainsbrain is the official Go client for the AINS Brain long-term memory API.
// It uses only the Go standard library and handles Idempotency-Key generation, safe retries
// with Retry-After backoff, 202 pending writes, AINS-As-User grants, and typed API errors.
package ainsbrain

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	mrand "math/rand/v2"
	"net/http"
	"net/url"
	"regexp"
	"strconv"
	"strings"
	"time"
)

const (
	// DefaultBaseURL is the public AINS Brain API base URL.
	DefaultBaseURL = "https://api-brain.ai-no-te.io"
	// DefaultTimeout is the per-attempt timeout for read operations.
	DefaultTimeout = 30 * time.Second
	// DefaultWriteTimeout is the per-attempt timeout for writes (retain, correct, delete).
	// The gateway may hold a write up to 240s before answering 202 (pending).
	DefaultWriteTimeout = 300 * time.Second
	// DefaultMaxRetryDelay caps Retry-After and exponential backoff waits.
	DefaultMaxRetryDelay = 60 * time.Second
	// DefaultWaitTimeout is the default timeout for WaitForRequest.
	DefaultWaitTimeout = 420 * time.Second
)

var (
	zonedRFC3339RE = regexp.MustCompile(`T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2})$`)
	plainIDRE      = regexp.MustCompile(`^[A-Za-z0-9._:-]+$`)
	stillRunningRE = regexp.MustCompile(`(?i)still running|is being created`)
	statusReqIDRE  = regexp.MustCompile(`/v1/requests/([^/?#]+)$`)
)

// Client calls the AINS Brain HTTPS API. Safe for concurrent use by multiple goroutines.
type Client struct {
	apiKey        string
	baseURL       string
	httpClient    *http.Client
	maxRetries    int
	timeout       time.Duration
	writeTimeout  time.Duration
	maxRetryDelay time.Duration
	sleep         func(context.Context, time.Duration) error
}

// Option configures a Client.
type Option func(*Client)

// WithBaseURL overrides the API base URL (e.g. for staging or local mocks).
func WithBaseURL(baseURL string) Option {
	return func(c *Client) { c.baseURL = strings.TrimRight(baseURL, "/") }
}

// WithHTTPClient sets a custom *http.Client (transport, proxy, TLS config).
func WithHTTPClient(hc *http.Client) Option {
	return func(c *Client) {
		if hc != nil {
			c.httpClient = hc
		}
	}
}

// WithMaxRetries sets retries after the first attempt for network errors, 429, and 5xx (default 2).
func WithMaxRetries(n int) Option {
	return func(c *Client) {
		if n >= 0 {
			c.maxRetries = n
		}
	}
}

// WithTimeout sets the per-attempt timeout for read operations (default 30s).
func WithTimeout(d time.Duration) Option {
	return func(c *Client) {
		if d > 0 {
			c.timeout = d
		}
	}
}

// WithWriteTimeout sets the per-attempt timeout for write operations (default 300s).
func WithWriteTimeout(d time.Duration) Option {
	return func(c *Client) {
		if d > 0 {
			c.writeTimeout = d
		}
	}
}

// WithMaxRetryDelay caps backoff and Retry-After delays (default 60s).
func WithMaxRetryDelay(d time.Duration) Option {
	return func(c *Client) {
		if d > 0 {
			c.maxRetryDelay = d
		}
	}
}

// CallOption configures an individual API call.
type CallOption func(*callOpts)

type callOpts struct {
	idempotencyKey string
	asUserID       string
}

// WithIdempotencyKey sets an explicit Idempotency-Key (reused across retries).
func WithIdempotencyKey(key string) CallOption {
	return func(o *callOpts) { o.idempotencyKey = key }
}

// WithAsUser sends the AINS-As-User header so another user can act under a grant.
func WithAsUser(userID string) CallOption {
	return func(o *callOpts) { o.asUserID = userID }
}

// New creates a new AINS Brain API client.
func New(apiKey string, opts ...Option) (*Client, error) {
	if strings.TrimSpace(apiKey) == "" {
		return nil, errors.New("ainsbrain: apiKey is required")
	}
	c := &Client{
		apiKey:        apiKey,
		baseURL:       DefaultBaseURL,
		httpClient:    &http.Client{},
		maxRetries:    2,
		timeout:       DefaultTimeout,
		writeTimeout:  DefaultWriteTimeout,
		maxRetryDelay: DefaultMaxRetryDelay,
		sleep:         sleepWithContext,
	}
	for _, opt := range opts {
		opt(c)
	}
	return c, nil
}

// Retain stores raw text for an end user (POST /v1/memories).
// If the gateway responds 202, resp.IsPending() is true; poll GetRequest or WaitForRequest.
func (c *Client) Retain(ctx context.Context, req RetainRequest, opts ...CallOption) (*RetainResponse, error) {
	if err := checkZoned("occurred_at", req.OccurredAt); err != nil {
		return nil, err
	}
	var out RetainResponse
	key, status, err := c.do(ctx, http.MethodPost, "/v1/memories", nil, req, &out, true, true, true, opts...)
	if err != nil {
		return nil, err
	}
	if status == http.StatusAccepted && out.IsPending() {
		out.IdempotencyKey = key
	}
	return &out, nil
}

// Recall queries stored facts for an end user (POST /v1/recall).
func (c *Client) Recall(ctx context.Context, req RecallRequest, opts ...CallOption) (*RecallResponse, error) {
	if err := checkZoned("as_of", req.AsOf); err != nil {
		return nil, err
	}
	var out RecallResponse
	_, _, err := c.do(ctx, http.MethodPost, "/v1/recall", nil, req, &out, true, false, true, opts...)
	if err != nil {
		return nil, err
	}
	return &out, nil
}

// Correct marks a stored fact as "update" or "never_true" (POST /v1/corrections).
func (c *Client) Correct(ctx context.Context, req CorrectionRequest, opts ...CallOption) (*CorrectionResponse, error) {
	var out CorrectionResponse
	key, status, err := c.do(ctx, http.MethodPost, "/v1/corrections", nil, req, &out, true, true, true, opts...)
	if err != nil {
		return nil, err
	}
	if status == http.StatusAccepted && out.IsPending() {
		out.IdempotencyKey = key
	}
	return &out, nil
}

// ListFacts returns one page of an end user's facts (GET /v1/users/{user_id}/facts).
func (c *Client) ListFacts(ctx context.Context, userID string, q *ListFactsOptions, opts ...CallOption) (*FactsPage, error) {
	params := url.Values{}
	if q != nil {
		if err := checkZoned("as_of", q.AsOf); err != nil {
			return nil, err
		}
		if q.AsOf != "" {
			params.Set("as_of", q.AsOf)
		}
		if q.Limit > 0 {
			params.Set("limit", strconv.Itoa(q.Limit))
		}
		if q.Cursor != "" {
			params.Set("cursor", q.Cursor)
		}
	}
	var out FactsPage
	_, _, err := c.do(ctx, http.MethodGet, "/v1/users/"+encodePathID(userID)+"/facts", params, nil, &out, true, false, true, opts...)
	if err != nil {
		return nil, err
	}
	return &out, nil
}

// History returns the change history of one fact (GET /v1/users/{user_id}/history).
func (c *Client) History(ctx context.Context, userID, factID string, opts ...CallOption) (*HistoryResponse, error) {
	params := url.Values{"fact_id": {factID}}
	var out HistoryResponse
	_, _, err := c.do(ctx, http.MethodGet, "/v1/users/"+encodePathID(userID)+"/history", params, nil, &out, true, false, true, opts...)
	if err != nil {
		return nil, err
	}
	return &out, nil
}

// GetRequest checks the outcome of a 202 pending write (GET /v1/requests/{request_id}).
// Sent without Idempotency-Key so every call reads the latest status.
func (c *Client) GetRequest(ctx context.Context, requestID string) (*RequestStatusResponse, error) {
	var out RequestStatusResponse
	_, _, err := c.do(ctx, http.MethodGet, "/v1/requests/"+encodePathID(requestID), nil, nil, &out, true, false, false)
	if err != nil {
		return nil, err
	}
	return &out, nil
}

// WaitForRequest polls GetRequest until status != "pending" or timeout elapses.
func (c *Client) WaitForRequest(ctx context.Context, requestID string, interval, timeout time.Duration) (*RequestStatusResponse, error) {
	if interval <= 0 {
		interval = time.Second
	}
	if timeout <= 0 {
		timeout = DefaultWaitTimeout
	}
	deadline := time.Now().Add(timeout)
	for {
		st, err := c.GetRequest(ctx, requestID)
		if err != nil {
			var apiErr *Error
			if !errors.As(err, &apiErr) || apiErr.Status != http.StatusNotFound || time.Now().After(deadline) {
				return nil, err
			}
		} else if st.Status != "pending" || time.Now().After(deadline) {
			return st, nil
		}
		wait := interval
		if rem := time.Until(deadline); rem < wait {
			wait = rem
		}
		if wait <= 0 {
			return st, nil
		}
		if err := c.sleep(ctx, wait); err != nil {
			return nil, err
		}
	}
}

// DeleteUser hard-deletes all data for an end user (DELETE /v1/users/{user_id}). Always US$0.
func (c *Client) DeleteUser(ctx context.Context, userID string, opts ...CallOption) (*DeletionReceipt, error) {
	var out DeletionReceipt
	_, _, err := c.do(ctx, http.MethodDelete, "/v1/users/"+encodePathID(userID), nil, nil, &out, true, true, true, opts...)
	if err != nil {
		return nil, err
	}
	return &out, nil
}

// ExportUser exports all stored data for an end user (GET /v1/users/{user_id}/export). Always US$0.
func (c *Client) ExportUser(ctx context.Context, userID string, opts ...CallOption) (*ExportResponse, error) {
	var out ExportResponse
	_, _, err := c.do(ctx, http.MethodGet, "/v1/users/"+encodePathID(userID)+"/export", nil, nil, &out, true, false, true, opts...)
	if err != nil {
		return nil, err
	}
	return &out, nil
}

// CreateGrant shares userID's memory with another user (POST /v1/users/{user_id}/grants).
func (c *Client) CreateGrant(ctx context.Context, userID string, req GrantRequest, opts ...CallOption) (*GrantInfo, error) {
	if err := checkZoned("expires_at", req.ExpiresAt); err != nil {
		return nil, err
	}
	var out GrantInfo
	_, _, err := c.do(ctx, http.MethodPost, "/v1/users/"+encodePathID(userID)+"/grants", nil, req, &out, true, false, true, opts...)
	if err != nil {
		return nil, err
	}
	return &out, nil
}

// ListGrants lists all grants created by userID (GET /v1/users/{user_id}/grants).
func (c *Client) ListGrants(ctx context.Context, userID string, opts ...CallOption) (*GrantsResponse, error) {
	var out GrantsResponse
	_, _, err := c.do(ctx, http.MethodGet, "/v1/users/"+encodePathID(userID)+"/grants", nil, nil, &out, true, false, true, opts...)
	if err != nil {
		return nil, err
	}
	return &out, nil
}

// RevokeGrant revokes a sharing grant immediately (DELETE /v1/users/{user_id}/grants/{grant_id}).
func (c *Client) RevokeGrant(ctx context.Context, userID, grantID string, opts ...CallOption) (*GrantInfo, error) {
	var out GrantInfo
	_, _, err := c.do(ctx, http.MethodDelete, "/v1/users/"+encodePathID(userID)+"/grants/"+encodePathID(grantID), nil, nil, &out, true, false, true, opts...)
	if err != nil {
		return nil, err
	}
	return &out, nil
}

// ListAccess returns the audit log of calls made under userID's grants (GET /v1/users/{user_id}/access).
func (c *Client) ListAccess(ctx context.Context, userID string, limit int, opts ...CallOption) (*AccessResponse, error) {
	params := url.Values{}
	if limit > 0 {
		params.Set("limit", strconv.Itoa(limit))
	}
	var out AccessResponse
	_, _, err := c.do(ctx, http.MethodGet, "/v1/users/"+encodePathID(userID)+"/access", params, nil, &out, true, false, true, opts...)
	if err != nil {
		return nil, err
	}
	return &out, nil
}

// Status checks service availability (GET /v1/status). No API key required.
func (c *Client) Status(ctx context.Context) (*StatusResponse, error) {
	var out StatusResponse
	_, _, err := c.do(ctx, http.MethodGet, "/v1/status", nil, nil, &out, false, false, false)
	if err != nil {
		return nil, err
	}
	return &out, nil
}

// Health checks gateway health (GET /health). No API key required.
func (c *Client) Health(ctx context.Context) (*HealthResponse, error) {
	var out HealthResponse
	_, _, err := c.do(ctx, http.MethodGet, "/health", nil, nil, &out, false, false, false)
	if err != nil {
		return nil, err
	}
	return &out, nil
}

func (c *Client) do(
	ctx context.Context,
	method, path string,
	query url.Values,
	body any,
	out any,
	auth, isWrite, keyed bool,
	opts ...CallOption,
) (string, int, error) {
	var co callOpts
	for _, fn := range opts {
		fn(&co)
	}
	var idemKey string
	if auth && keyed {
		idemKey = co.idempotencyKey
		if idemKey == "" {
			idemKey = newIdempotencyKey()
		}
	}

	var payload []byte
	if body != nil {
		var err error
		payload, err = json.Marshal(body)
		if err != nil {
			return idemKey, 0, fmt.Errorf("ainsbrain: marshal request: %w", err)
		}
	}

	fullURL := c.baseURL + path
	if len(query) > 0 {
		fullURL += "?" + query.Encode()
	}

	perTry := c.timeout
	if isWrite {
		perTry = c.writeTimeout
	}

	var lastErr *Error
	for attempt := 0; attempt <= c.maxRetries; attempt++ {
		if attempt > 0 {
			if err := c.sleep(ctx, c.backoff(attempt, lastErr)); err != nil {
				return idemKey, 0, err
			}
		}

		tryCtx, cancel := context.WithTimeout(ctx, perTry)
		var reader io.Reader
		if payload != nil {
			reader = bytes.NewReader(payload)
		}
		req, err := http.NewRequestWithContext(tryCtx, method, fullURL, reader)
		if err != nil {
			cancel()
			return idemKey, 0, err
		}
		req.Header.Set("Accept", "application/json")
		if payload != nil {
			req.Header.Set("Content-Type", "application/json")
		}
		if auth {
			req.Header.Set("Authorization", "Bearer "+c.apiKey)
			if idemKey != "" {
				req.Header.Set("Idempotency-Key", idemKey)
			}
			if co.asUserID != "" {
				req.Header.Set("AINS-As-User", co.asUserID)
			}
		}

		res, err := c.httpClient.Do(req)
		if err != nil {
			cancel()
			if ctx.Err() != nil {
				return idemKey, 0, ctx.Err()
			}
			code := "connection_error"
			msg := fmt.Sprintf("could not reach API: %v", err)
			if errors.Is(tryCtx.Err(), context.DeadlineExceeded) {
				code = "timeout"
				msg = fmt.Sprintf("no answer within %s", perTry)
			}
			lastErr = &Error{Status: 0, Code: code, Message: msg, IdempotencyKey: idemKey}
			continue
		}

		raw, readErr := io.ReadAll(res.Body)
		res.Body.Close()
		cancel()
		if readErr != nil {
			lastErr = &Error{Status: 0, Code: "connection_error", Message: readErr.Error(), IdempotencyKey: idemKey}
			continue
		}

		rid := res.Header.Get("X-Request-Id")
		if res.StatusCode >= 200 && res.StatusCode < 300 {
			if out != nil && len(raw) > 0 {
				if err := json.Unmarshal(raw, out); err != nil {
					return idemKey, res.StatusCode, &Error{
						Status:         res.StatusCode,
						Code:           "invalid_response",
						Message:        fmt.Sprintf("HTTP %d returned non-JSON body", res.StatusCode),
						RequestID:      rid,
						IdempotencyKey: idemKey,
					}
				}
			}
			return idemKey, res.StatusCode, nil
		}

		apiErr := parseAPIError(res.StatusCode, rid, res.Header.Get("Retry-After"), idemKey, raw)
		lastErr = apiErr
		if !apiErr.IsRetryable() {
			return idemKey, res.StatusCode, apiErr
		}
	}
	return idemKey, 0, lastErr
}

func parseAPIError(status int, rid, retryAfterHdr, idemKey string, body []byte) *Error {
	var env struct {
		Error struct {
			Code      string `json:"code"`
			Message   string `json:"message"`
			RequestID string `json:"request_id"`
			StatusURL string `json:"status_url"`
		} `json:"error"`
	}
	_ = json.Unmarshal(body, &env)
	code := env.Error.Code
	if code == "" {
		code = fmt.Sprintf("http_%d", status)
	}
	msg := env.Error.Message
	if msg == "" {
		msg = fmt.Sprintf("HTTP %d", status)
	}
	if rid == "" {
		rid = env.Error.RequestID
	}
	e := &Error{
		Status:         status,
		Code:           code,
		Message:        msg,
		RequestID:      rid,
		RetryAfter:     parseRetryAfter(retryAfterHdr),
		IdempotencyKey: idemKey,
		StatusURL:      env.Error.StatusURL,
	}
	if m := statusReqIDRE.FindStringSubmatch(env.Error.StatusURL); len(m) == 2 {
		e.FirstRequestID = m[1]
	}
	return e
}

func (c *Client) backoff(attempt int, last *Error) time.Duration {
	if last != nil && last.RetryAfter > 0 {
		if last.RetryAfter > c.maxRetryDelay {
			return c.maxRetryDelay
		}
		return last.RetryAfter
	}
	d := 500 * time.Millisecond << (attempt - 1)
	if d > 8*time.Second {
		d = 8 * time.Second
	}
	if d > c.maxRetryDelay {
		d = c.maxRetryDelay
	}
	return d + time.Duration(mrand.IntN(100))*time.Millisecond
}

func parseRetryAfter(h string) time.Duration {
	h = strings.TrimSpace(h)
	if h == "" {
		return 0
	}
	if secs, err := strconv.ParseFloat(h, 64); err == nil && secs > 0 {
		return time.Duration(secs * float64(time.Second))
	}
	if at, err := http.ParseTime(h); err == nil {
		if d := time.Until(at); d > 0 {
			return d
		}
	}
	return 0
}

func checkZoned(field, val string) error {
	if val == "" {
		return nil
	}
	if !zonedRFC3339RE.MatchString(val) {
		return fmt.Errorf("ainsbrain: %s must be an RFC 3339 time with a time zone (e.g. 2026-06-01T09:00:00Z), got %q", field, val)
	}
	return nil
}

func encodePathID(id string) string {
	if plainIDRE.MatchString(id) {
		return id
	}
	return url.PathEscape(id)
}

func newIdempotencyKey() string {
	var b [16]byte
	_, _ = rand.Read(b[:])
	return "sdk_" + hex.EncodeToString(b[:])
}

func sleepWithContext(ctx context.Context, d time.Duration) error {
	t := time.NewTimer(d)
	defer t.Stop()
	select {
	case <-ctx.Done():
		return ctx.Err()
	case <-t.C:
		return nil
	}
}
