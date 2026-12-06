# AINS Brain — Rust SDK

Official async Rust client for the AINS Brain dated long-term memory API.

## Install

```toml
# Cargo.toml
[dependencies]
ains-brain = { git = "https://github.com/union-mate/ains-brain-sdk", tag = "rust/v0.1.0-beta.1" }
tokio = { version = "1", features = ["macros", "rt-multi-thread"] }
```

## Quickstart

```rust
use ains_brain::{AinsBrain, RecallRequest, RetainRequest};

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let brain = AinsBrain::new(std::env::var("AINS_BRAIN_API_KEY")?)?;

    // Store raw text (automatic Idempotency-Key + retries)
    let res = brain
        .retain(
            &RetainRequest {
                user_id: "user-1".into(),
                text: "We moved to 88 George St, Sydney 2000 last week.".into(),
                occurred_at: None,
            },
            None,
        )
        .await?;

    if res.is_pending() {
        let st = brain
            .wait_for_request(
                res.request_id.as_deref().unwrap(),
                std::time::Duration::from_secs(1),
                ains_brain::DEFAULT_WAIT_TIMEOUT,
            )
            .await?;
        println!("settled: {}", st.status);
    }

    // Recall current facts (add as_of for any past RFC 3339 date)
    let rec = brain
        .recall(
            &RecallRequest {
                user_id: "user-1".into(),
                query: "Where should we ship this order?".into(),
                as_of: None,
                limit: None,
            },
            None,
        )
        .await?;

    for f in rec.facts {
        println!("{}: {} ({:?})", f.id, f.fact, f.source_text);
    }
    Ok(())
}
```
