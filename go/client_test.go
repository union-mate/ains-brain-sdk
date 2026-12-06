package ainsbrain

import (
	"context"
	"errors"
	"net/http"
	"net/http/httptest"
	"sync/atomic"
	"testing"
	"time"
)

func TestRetainRecallAndHeaders(t *testing.T) {
	var gotAuth, gotIdem, gotAsUser string
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		gotAuth = r.Header.Get("Authorization")
		gotIdem = r.Header.Get("Idempotency-Key")
		gotAsUser = r.Header.Get("AINS-As-User")
		w.Header().Set("X-Request-Id", "req_123")
		switch r.URL.Path {
		case "/v1/memories":
			w.Write([]byte(`{"facts":[{"id":"fact_1","fact":"Lives in Sydney","source_text":"Moved to Sydney."}],"units":5}`))
		case "/v1/recall":
			w.Write([]byte(`{"facts":[{"id":"fact_1","fact":"Lives in Sydney","why":"told today"}],"units":3}`))
		default:
			w.WriteHeader(404)
		}
	}))
	defer srv.Close()

	c, err := New("ainsb_test_abc", WithBaseURL(srv.URL))
	if err != nil {
		t.Fatal(err)
	}
	c.sleep = func(context.Context, time.Duration) error { return nil }

	res, err := c.Retain(context.Background(), RetainRequest{
		UserID:     "user-1",
		Text:       "Moved to Sydney.",
		OccurredAt: "2026-09-12T10:00:00Z",
	}, WithAsUser("bob"))
	if err != nil {
		t.Fatal(err)
	}
	if res.IsPending() || len(res.Facts) != 1 || res.Facts[0].ID != "fact_1" {
		t.Fatalf("unexpected retain: %+v", res)
	}
	if gotAuth != "Bearer ainsb_test_abc" || gotIdem == "" || gotAsUser != "bob" {
		t.Fatalf("headers mismatch: auth=%q idem=%q asUser=%q", gotAuth, gotIdem, gotAsUser)
	}

	rec, err := c.Recall(context.Background(), RecallRequest{UserID: "user-1", Query: "Where?"})
	if err != nil || len(rec.Facts) != 1 || rec.Facts[0].ID != "fact_1" {
		t.Fatalf("unexpected recall: %+v %v", rec, err)
	}
}

func TestRetriesSameIdempotencyKeyAndHonorsAtCapacityNoRetry(t *testing.T) {
	var attempts atomic.Int32
	var keys []string
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		n := attempts.Add(1)
		keys = append(keys, r.Header.Get("Idempotency-Key"))
		if r.URL.Path == "/v1/memories" && n == 1 {
			w.Header().Set("Retry-After", "1")
			w.WriteHeader(429)
			w.Write([]byte(`{"error":{"code":"rate_limited","message":"slow down"}}`))
			return
		}
		if r.URL.Path == "/v1/recall" {
			w.WriteHeader(503)
			w.Write([]byte(`{"error":{"code":"at_capacity","message":"full"}}`))
			return
		}
		w.Write([]byte(`{"facts":[],"units":1}`))
	}))
	defer srv.Close()

	c, _ := New("ainsb_test_abc", WithBaseURL(srv.URL))
	c.sleep = func(context.Context, time.Duration) error { return nil }

	if _, err := c.Retain(context.Background(), RetainRequest{UserID: "u1", Text: "hi"}); err != nil {
		t.Fatalf("expected retry success, got %v", err)
	}
	if len(keys) != 2 || keys[0] != keys[1] {
		t.Fatalf("expected same Idempotency-Key across retry, got %v", keys)
	}

	attempts.Store(0)
	_, err := c.Recall(context.Background(), RecallRequest{UserID: "u1", Query: "hi"})
	var apiErr *Error
	if !errors.As(err, &apiErr) || apiErr.Code != "at_capacity" || attempts.Load() != 1 {
		t.Fatalf("503 at_capacity must not be retried: err=%v attempts=%d", err, attempts.Load())
	}
}

func TestPending202AndWaitForRequest(t *testing.T) {
	var polls atomic.Int32
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/v1/memories":
			w.WriteHeader(202)
			w.Write([]byte(`{"status":"pending","request_id":"req_p1","status_url":"/v1/requests/req_p1"}`))
		case "/v1/requests/req_p1":
			if r.Header.Get("Idempotency-Key") != "" {
				t.Errorf("GetRequest must not send Idempotency-Key")
			}
			if polls.Add(1) == 1 {
				w.Write([]byte(`{"request_id":"req_p1","status":"pending"}`))
				return
			}
			w.Write([]byte(`{"request_id":"req_p1","status":"stored","charged":true}`))
		}
	}))
	defer srv.Close()

	c, _ := New("ainsb_test_abc", WithBaseURL(srv.URL))
	c.sleep = func(context.Context, time.Duration) error { return nil }

	res, err := c.Retain(context.Background(), RetainRequest{UserID: "u1", Text: "slow write"})
	if err != nil || !res.IsPending() || res.IdempotencyKey == "" {
		t.Fatalf("expected 202 pending with key, got %+v %v", res, err)
	}
	st, err := c.WaitForRequest(context.Background(), res.RequestID, time.Millisecond, time.Second)
	if err != nil || st.Status != "stored" {
		t.Fatalf("expected stored, got %+v %v", st, err)
	}
}

func TestZonedTimestampValidation(t *testing.T) {
	c, _ := New("ainsb_test_abc")
	if _, err := c.Retain(context.Background(), RetainRequest{UserID: "u1", Text: "hi", OccurredAt: "2026-06-01T09:00:00"}); err == nil {
		t.Fatal("expected error for timestamp without timezone")
	}
}
