package ainsbrain

import (
	"fmt"
	"time"
)

// Fact is a stored fact with verbatim provenance and effective timestamps.
type Fact struct {
	ID            string `json:"id"`
	Fact          string `json:"fact"`
	SourceText    string `json:"source_text,omitempty"`
	SaidAt        string `json:"said_at,omitempty"`
	EffectiveFrom string `json:"effective_from,omitempty"`
	Status        string `json:"status,omitempty"`
}

// SupersededFact references a prior fact replaced by an update.
type SupersededFact struct {
	ID         string `json:"id"`
	Fact       string `json:"fact,omitempty"`
	ValidUntil string `json:"valid_until,omitempty"`
}

// RetainRequest is the body of POST /v1/memories.
type RetainRequest struct {
	UserID     string `json:"user_id"`
	Text       string `json:"text"`
	OccurredAt string `json:"occurred_at,omitempty"`
}

// RetainResponse is returned by Retain. When Status == "pending" (HTTP 202),
// IsPending() is true and you should poll GetRequest or WaitForRequest.
type RetainResponse struct {
	Facts      []Fact           `json:"facts,omitempty"`
	Superseded []SupersededFact `json:"superseded,omitempty"`
	Units      int64            `json:"units,omitempty"`
	// Populated on HTTP 202 (pending write)
	Status         string `json:"status,omitempty"`
	RequestID      string `json:"request_id,omitempty"`
	StatusURL      string `json:"status_url,omitempty"`
	IdempotencyKey string `json:"-"`
}

// IsPending reports whether the gateway answered HTTP 202 (write still settling).
func (r *RetainResponse) IsPending() bool {
	return r != nil && r.Status == "pending" && r.RequestID != ""
}

// RecallRequest is the body of POST /v1/recall.
type RecallRequest struct {
	UserID string `json:"user_id"`
	Query  string `json:"query"`
	AsOf   string `json:"as_of,omitempty"`
	Limit  int    `json:"limit,omitempty"`
}

// RecalledFact is one fact returned by POST /v1/recall.
type RecalledFact struct {
	ID            string `json:"id"`
	Fact          string `json:"fact"`
	SourceText    string `json:"source_text,omitempty"`
	Why           string `json:"why,omitempty"`
	SaidAt        string `json:"said_at,omitempty"`
	EffectiveFrom string `json:"effective_from,omitempty"`
	Status        string `json:"status,omitempty"`
}

// RecallResponse is returned by POST /v1/recall.
type RecallResponse struct {
	Facts []RecalledFact `json:"facts"`
	Units int64          `json:"units,omitempty"`
	AsOf  string         `json:"as_of,omitempty"`
}

// CorrectionRequest is the body of POST /v1/corrections.
// Kind must be "update" or "never_true".
type CorrectionRequest struct {
	UserID string `json:"user_id"`
	FactID string `json:"fact_id"`
	Kind   string `json:"kind"`
	Note   string `json:"note,omitempty"`
}

// CorrectionResponse is returned by POST /v1/corrections.
type CorrectionResponse struct {
	FactID         string `json:"fact_id,omitempty"`
	Kind           string `json:"kind,omitempty"`
	Status         string `json:"status,omitempty"`
	RequestID      string `json:"request_id,omitempty"`
	StatusURL      string `json:"status_url,omitempty"`
	IdempotencyKey string `json:"-"`
}

// IsPending reports whether the correction answered HTTP 202.
func (r *CorrectionResponse) IsPending() bool {
	return r != nil && r.Status == "pending" && r.RequestID != ""
}

// ListFactsOptions configures GET /v1/users/{user_id}/facts.
type ListFactsOptions struct {
	AsOf   string
	Limit  int
	Cursor string
}

// FactsPage is one page returned by ListFacts.
type FactsPage struct {
	Facts      []Fact  `json:"facts"`
	AsOf       string  `json:"as_of,omitempty"`
	NextCursor *string `json:"next_cursor,omitempty"`
}

// Change is one history entry for a fact.
type Change struct {
	Kind      string `json:"kind"`
	At        string `json:"at"`
	Fact      string `json:"fact,omitempty"`
	Note      string `json:"note,omitempty"`
	SourceText string `json:"source_text,omitempty"`
}

// HistoryResponse is returned by GET /v1/users/{user_id}/history.
type HistoryResponse struct {
	FactID  string   `json:"fact_id"`
	Changes []Change `json:"changes"`
}

// RequestStatusResponse is returned by GET /v1/requests/{request_id}.
type RequestStatusResponse struct {
	RequestID string `json:"request_id"`
	Status    string `json:"status"` // pending | stored | not_stored | review
	Charged   *bool  `json:"charged,omitempty"`
}

// DeletionReceipt is returned by DELETE /v1/users/{user_id}.
type DeletionReceipt struct {
	UserID    string `json:"user_id"`
	Deleted   bool   `json:"deleted"`
	DeletedAt string `json:"deleted_at,omitempty"`
	ReceiptID string `json:"receipt_id"`
}

// ExportResponse is returned by GET /v1/users/{user_id}/export.
type ExportResponse struct {
	UserID     string         `json:"user_id"`
	ExportedAt string         `json:"exported_at,omitempty"`
	Sections   map[string]any `json:"sections,omitempty"`
}

// GrantRequest is the body of POST /v1/users/{user_id}/grants.
type GrantRequest struct {
	ToUserID  string `json:"to_user_id"`
	Scope     string `json:"scope"` // "read" | "read_write"
	ExpiresAt string `json:"expires_at,omitempty"`
}

// GrantInfo describes a sharing grant.
type GrantInfo struct {
	ID         string  `json:"id"`
	FromUserID string  `json:"from_user_id,omitempty"`
	ToUserID   string  `json:"to_user_id"`
	Scope      string  `json:"scope"`
	CreatedAt  string  `json:"created_at,omitempty"`
	ExpiresAt  *string `json:"expires_at,omitempty"`
	RevokedAt  *string `json:"revoked_at,omitempty"`
}

// GrantsResponse is returned by GET /v1/users/{user_id}/grants.
type GrantsResponse struct {
	Grants []GrantInfo `json:"grants"`
}

// AccessInfo is one entry in a user's sharing access audit log.
type AccessInfo struct {
	At       string `json:"at"`
	AsUserID string `json:"as_user_id"`
	Op       string `json:"op"`
	GrantID  string `json:"grant_id,omitempty"`
}

// AccessResponse is returned by GET /v1/users/{user_id}/access.
type AccessResponse struct {
	Access []AccessInfo `json:"access"`
}

// StatusResponse is returned by GET /v1/status.
type StatusResponse struct {
	Status    string `json:"status"`
	CheckedAt string `json:"checked_at,omitempty"`
}

// HealthResponse is returned by GET /health.
type HealthResponse struct {
	Status string `json:"status"`
}

// Error is a typed error returned by the AINS Brain API or transport layer.
type Error struct {
	Status         int
	Code           string
	Message        string
	RequestID      string
	RetryAfter     time.Duration
	IdempotencyKey string
	StatusURL      string
	FirstRequestID string
}

func (e *Error) Error() string {
	if e.RequestID != "" {
		return fmt.Sprintf("ainsbrain: %s (HTTP %d, code=%s, request_id=%s)", e.Message, e.Status, e.Code, e.RequestID)
	}
	return fmt.Sprintf("ainsbrain: %s (HTTP %d, code=%s)", e.Message, e.Status, e.Code)
}

// IsRetryable reports whether this error is safe to retry with the same Idempotency-Key.
func (e *Error) IsRetryable() bool {
	if e == nil {
		return false
	}
	if e.Status == 0 {
		return true
	}
	if e.Code == "at_capacity" {
		return false
	}
	if e.Status == 409 && e.Code == "idempotency_conflict" && stillRunningRE.MatchString(e.Message) {
		return true
	}
	return e.Status == 429 || e.Status >= 500
}
