use ains_brain::{AinsBrain, Error, RecallRequest, RequestOptions, RetainRequest};
use std::sync::{
    atomic::{AtomicUsize, Ordering},
    Arc,
};
use std::time::Duration;
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::TcpListener;

async fn spawn_mock<F>(handler: F) -> String
where
    F: Fn(&str, usize) -> (u16, &'static str, String) + Send + Sync + 'static,
{
    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
    let addr = listener.local_addr().unwrap();
    let count = Arc::new(AtomicUsize::new(0));
    let handler = Arc::new(handler);
    tokio::spawn(async move {
        while let Ok((mut sock, _)) = listener.accept().await {
            let n = count.fetch_add(1, Ordering::SeqCst) + 1;
            let h = handler.clone();
            tokio::spawn(async move {
                let mut buf = [0u8; 4096];
                let bytes = sock.read(&mut buf).await.unwrap_or(0);
                let req = String::from_utf8_lossy(&buf[..bytes]);
                let (status, extra_hdr, body) = h(&req, n);
                let resp = format!(
                    "HTTP/1.1 {status} OK\r\nContent-Type: application/json\r\nX-Request-Id: req_t{n}\r\n{extra_hdr}Content-Length: {}\r\nConnection: close\r\n\r\n{body}",
                    body.len()
                );
                let _ = sock.write_all(resp.as_bytes()).await;
            });
        }
    });
    format!("http://{addr}")
}

#[tokio::test]
async fn retain_recall_and_headers() {
    let base = spawn_mock(|req, _| {
        assert!(req.contains("authorization: Bearer ainsb_test_1") || req.contains("Authorization: Bearer ainsb_test_1"));
        if req.starts_with("POST /v1/memories ") {
            assert!(req.to_ascii_lowercase().contains("ains-as-user: bob"));
            (
                200,
                "",
                r#"{"facts":[{"id":"fact_1","fact":"Lives in Sydney","source_text":"Moved."}],"units":5}"#.to_string(),
            )
        } else {
            (
                200,
                "",
                r#"{"facts":[{"id":"fact_1","fact":"Lives in Sydney"}],"units":3}"#.to_string(),
            )
        }
    })
    .await;

    let brain = AinsBrain::builder("ainsb_test_1").base_url(base).build().unwrap();
    let opts = RequestOptions {
        as_user_id: Some("bob".to_string()),
        ..Default::default()
    };
    let r = brain
        .retain(
            &RetainRequest {
                user_id: "user-1".to_string(),
                text: "Moved.".to_string(),
                occurred_at: Some("2026-09-12T10:00:00Z".to_string()),
            },
            Some(&opts),
        )
        .await
        .unwrap();
    assert!(!r.is_pending());
    assert_eq!(r.facts[0].id, "fact_1");

    let rec = brain
        .recall(
            &RecallRequest {
                user_id: "user-1".to_string(),
                query: "Where?".to_string(),
                as_of: None,
                limit: None,
            },
            None,
        )
        .await
        .unwrap();
    assert_eq!(rec.facts[0].id, "fact_1");
}

#[tokio::test]
async fn pending_202_and_at_capacity_no_retry() {
    let base = spawn_mock(|req, n| {
        if req.starts_with("POST /v1/memories ") {
            (
                202,
                "",
                r#"{"status":"pending","request_id":"req_p1","status_url":"/v1/requests/req_p1"}"#.to_string(),
            )
        } else if req.starts_with("GET /v1/requests/req_p1 ") {
            assert!(!req.to_ascii_lowercase().contains("idempotency-key:"));
            (200, "", r#"{"request_id":"req_p1","status":"stored","charged":true}"#.to_string())
        } else {
            let _ = n;
            (503, "", r#"{"error":{"code":"at_capacity","message":"full"}}"#.to_string())
        }
    })
    .await;

    let brain = AinsBrain::builder("ainsb_test_1").base_url(base).build().unwrap();
    let res = brain
        .retain(
            &RetainRequest {
                user_id: "u1".to_string(),
                text: "slow".to_string(),
                occurred_at: None,
            },
            None,
        )
        .await
        .unwrap();
    assert!(res.is_pending());
    assert!(res.idempotency_key.is_some());
    let st = brain
        .wait_for_request(res.request_id.as_deref().unwrap(), Duration::from_millis(5), Duration::from_secs(1))
        .await
        .unwrap();
    assert_eq!(st.status, "stored");

    let err = brain
        .recall(
            &RecallRequest {
                user_id: "u1".to_string(),
                query: "q".to_string(),
                as_of: None,
                limit: None,
            },
            None,
        )
        .await
        .unwrap_err();
    assert!(matches!(err, Error::Api(ref api) if api.status == 503 && api.code == "at_capacity"));
}

#[tokio::test]
async fn rejects_naive_timestamp() {
    let brain = AinsBrain::new("ainsb_test_1").unwrap();
    let err = brain
        .retain(
            &RetainRequest {
                user_id: "u1".to_string(),
                text: "hi".to_string(),
                occurred_at: Some("2026-06-01T09:00:00".to_string()),
            },
            None,
        )
        .await
        .unwrap_err();
    assert!(matches!(err, Error::InvalidInput(_)));
}
