use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::time::Duration;
use thiserror::Error;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Fact {
    pub id: String,
    pub fact: String,
    #[serde(default)]
    pub source_text: Option<String>,
    #[serde(default)]
    pub said_at: Option<String>,
    #[serde(default)]
    pub effective_from: Option<String>,
    #[serde(default)]
    pub status: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SupersededFact {
    pub id: String,
    #[serde(default)]
    pub fact: Option<String>,
    #[serde(default)]
    pub valid_until: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RetainRequest {
    pub user_id: String,
    pub text: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub occurred_at: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RetainResponse {
    #[serde(default)]
    pub facts: Vec<Fact>,
    #[serde(default)]
    pub superseded: Vec<SupersededFact>,
    #[serde(default)]
    pub units: i64,
    #[serde(default)]
    pub status: Option<String>,
    #[serde(default)]
    pub request_id: Option<String>,
    #[serde(default)]
    pub status_url: Option<String>,
    #[serde(skip)]
    pub idempotency_key: Option<String>,
}

impl RetainResponse {
    pub fn is_pending(&self) -> bool {
        self.status.as_deref() == Some("pending") && self.request_id.is_some()
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RecallRequest {
    pub user_id: String,
    pub query: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub as_of: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub limit: Option<u32>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RecalledFact {
    pub id: String,
    pub fact: String,
    #[serde(default)]
    pub source_text: Option<String>,
    #[serde(default)]
    pub why: Option<String>,
    #[serde(default)]
    pub said_at: Option<String>,
    #[serde(default)]
    pub effective_from: Option<String>,
    #[serde(default)]
    pub status: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RecallResponse {
    #[serde(default)]
    pub facts: Vec<RecalledFact>,
    #[serde(default)]
    pub units: i64,
    #[serde(default)]
    pub as_of: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CorrectionRequest {
    pub user_id: String,
    pub fact_id: String,
    pub kind: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub note: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CorrectionResponse {
    #[serde(default)]
    pub fact_id: Option<String>,
    #[serde(default)]
    pub kind: Option<String>,
    #[serde(default)]
    pub status: Option<String>,
    #[serde(default)]
    pub request_id: Option<String>,
    #[serde(default)]
    pub status_url: Option<String>,
    #[serde(skip)]
    pub idempotency_key: Option<String>,
}

impl CorrectionResponse {
    pub fn is_pending(&self) -> bool {
        self.status.as_deref() == Some("pending") && self.request_id.is_some()
    }
}

#[derive(Debug, Clone, Default)]
pub struct ListFactsOptions {
    pub as_of: Option<String>,
    pub limit: Option<u32>,
    pub cursor: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct FactsPage {
    #[serde(default)]
    pub facts: Vec<Fact>,
    #[serde(default)]
    pub as_of: Option<String>,
    #[serde(default)]
    pub next_cursor: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Change {
    pub kind: String,
    pub at: String,
    #[serde(default)]
    pub fact: Option<String>,
    #[serde(default)]
    pub note: Option<String>,
    #[serde(default)]
    pub source_text: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HistoryResponse {
    pub fact_id: String,
    #[serde(default)]
    pub changes: Vec<Change>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RequestStatusResponse {
    pub request_id: String,
    pub status: String,
    #[serde(default)]
    pub charged: Option<bool>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DeletionReceipt {
    pub user_id: String,
    pub deleted: bool,
    #[serde(default)]
    pub deleted_at: Option<String>,
    pub receipt_id: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ExportResponse {
    pub user_id: String,
    #[serde(default)]
    pub exported_at: Option<String>,
    #[serde(default)]
    pub sections: HashMap<String, serde_json::Value>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GrantRequest {
    pub to_user_id: String,
    pub scope: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub expires_at: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GrantInfo {
    pub id: String,
    #[serde(default)]
    pub from_user_id: Option<String>,
    pub to_user_id: String,
    pub scope: String,
    #[serde(default)]
    pub created_at: Option<String>,
    #[serde(default)]
    pub expires_at: Option<String>,
    #[serde(default)]
    pub revoked_at: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GrantsResponse {
    #[serde(default)]
    pub grants: Vec<GrantInfo>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AccessInfo {
    pub at: String,
    pub as_user_id: String,
    pub op: String,
    #[serde(default)]
    pub grant_id: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct AccessResponse {
    #[serde(default)]
    pub access: Vec<AccessInfo>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct StatusResponse {
    pub status: String,
    #[serde(default)]
    pub checked_at: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HealthResponse {
    pub status: String,
}

#[derive(Debug, Clone, Default)]
pub struct RequestOptions {
    pub idempotency_key: Option<String>,
    pub as_user_id: Option<String>,
}

#[derive(Debug, Error)]
pub enum Error {
    #[error("ains-brain API error (HTTP {status}, code={code}): {message}")]
    Api {
        status: u16,
        code: String,
        message: String,
        request_id: Option<String>,
        retry_after: Option<Duration>,
        idempotency_key: Option<String>,
        status_url: Option<String>,
        first_request_id: Option<String>,
    },
    #[error("ains-brain connection error: {message}")]
    Connection {
        message: String,
        idempotency_key: Option<String>,
    },
    #[error("ains-brain invalid input: {0}")]
    InvalidInput(String),
    #[error("ains-brain invalid response (HTTP {status}): {message}")]
    InvalidResponse {
        status: u16,
        message: String,
        request_id: Option<String>,
    },
}

impl Error {
    pub fn is_retryable(&self) -> bool {
        match self {
            Error::Connection { .. } => true,
            Error::Api {
                status,
                code,
                message,
                ..
            } => {
                if code == "at_capacity" {
                    return false;
                }
                if *status == 409 && code == "idempotency_conflict" {
                    let lower = message.to_ascii_lowercase();
                    return lower.contains("still running") || lower.contains("is being created");
                }
                *status == 429 || *status >= 500
            }
            Error::InvalidInput(_) | Error::InvalidResponse { .. } => false,
        }
    }

    pub fn retry_after(&self) -> Option<Duration> {
        match self {
            Error::Api { retry_after, .. } => *retry_after,
            _ => None,
        }
    }
}
