//! Official Rust SDK for the AINS Brain dated long-term memory API.

pub mod types;
pub use types::*;

use reqwest::Method;
use serde::de::DeserializeOwned;
use serde::Serialize;
use std::time::{Duration, Instant};
use uuid::Uuid;

pub const DEFAULT_BASE_URL: &str = "https://api-brain.ai-no-te.io";
pub const DEFAULT_TIMEOUT: Duration = Duration::from_secs(30);
pub const DEFAULT_WRITE_TIMEOUT: Duration = Duration::from_secs(300);
pub const DEFAULT_MAX_RETRY_DELAY: Duration = Duration::from_secs(60);
pub const DEFAULT_WAIT_TIMEOUT: Duration = Duration::from_secs(420);

#[derive(Debug, Clone)]
pub struct AinsBrain {
    api_key: String,
    base_url: String,
    http: reqwest::Client,
    max_retries: usize,
    timeout: Duration,
    write_timeout: Duration,
    max_retry_delay: Duration,
}

#[derive(Debug)]
pub struct ClientBuilder {
    api_key: String,
    base_url: String,
    http: Option<reqwest::Client>,
    max_retries: usize,
    timeout: Duration,
    write_timeout: Duration,
    max_retry_delay: Duration,
}

impl ClientBuilder {
    pub fn new(api_key: impl Into<String>) -> Self {
        Self {
            api_key: api_key.into(),
            base_url: DEFAULT_BASE_URL.to_string(),
            http: None,
            max_retries: 2,
            timeout: DEFAULT_TIMEOUT,
            write_timeout: DEFAULT_WRITE_TIMEOUT,
            max_retry_delay: DEFAULT_MAX_RETRY_DELAY,
        }
    }

    pub fn base_url(mut self, url: impl Into<String>) -> Self {
        self.base_url = url.into().trim_end_matches('/').to_string();
        self
    }

    pub fn http_client(mut self, client: reqwest::Client) -> Self {
        self.http = Some(client);
        self
    }

    pub fn max_retries(mut self, n: usize) -> Self {
        self.max_retries = n;
        self
    }

    pub fn timeout(mut self, d: Duration) -> Self {
        self.timeout = d;
        self
    }

    pub fn write_timeout(mut self, d: Duration) -> Self {
        self.write_timeout = d;
        self
    }

    pub fn max_retry_delay(mut self, d: Duration) -> Self {
        self.max_retry_delay = d;
        self
    }

    pub fn build(self) -> Result<AinsBrain, Error> {
        if self.api_key.trim().is_empty() {
            return Err(Error::InvalidInput("api_key is required".to_string()));
        }
        let http = match self.http {
            Some(c) => c,
            None => reqwest::Client::builder()
                .build()
                .map_err(|e| Error::Connection {
                    message: e.to_string(),
                    idempotency_key: None,
                })?,
        };
        Ok(AinsBrain {
            api_key: self.api_key,
            base_url: self.base_url,
            http,
            max_retries: self.max_retries,
            timeout: self.timeout,
            write_timeout: self.write_timeout,
            max_retry_delay: self.max_retry_delay,
        })
    }
}

impl AinsBrain {
    pub fn new(api_key: impl Into<String>) -> Result<Self, Error> {
        ClientBuilder::new(api_key).build()
    }

    pub fn builder(api_key: impl Into<String>) -> ClientBuilder {
        ClientBuilder::new(api_key)
    }

    pub async fn retain(
        &self,
        req: &RetainRequest,
        opts: Option<&RequestOptions>,
    ) -> Result<RetainResponse, Error> {
        if let Some(ts) = req.occurred_at.as_deref() {
            check_zoned("occurred_at", ts)?;
        }
        let (mut out, status, key): (RetainResponse, u16, Option<String>) = self
            .send(Method::POST, "/v1/memories", &[], Some(req), true, true, true, opts)
            .await?;
        if status == 202 && out.is_pending() {
            out.idempotency_key = key;
        }
        Ok(out)
    }

    pub async fn recall(
        &self,
        req: &RecallRequest,
        opts: Option<&RequestOptions>,
    ) -> Result<RecallResponse, Error> {
        if let Some(ts) = req.as_of.as_deref() {
            check_zoned("as_of", ts)?;
        }
        let (out, _, _) = self
            .send(Method::POST, "/v1/recall", &[], Some(req), true, false, true, opts)
            .await?;
        Ok(out)
    }

    pub async fn correct(
        &self,
        req: &CorrectionRequest,
        opts: Option<&RequestOptions>,
    ) -> Result<CorrectionResponse, Error> {
        let (mut out, status, key): (CorrectionResponse, u16, Option<String>) = self
            .send(Method::POST, "/v1/corrections", &[], Some(req), true, true, true, opts)
            .await?;
        if status == 202 && out.is_pending() {
            out.idempotency_key = key;
        }
        Ok(out)
    }

    pub async fn list_facts(
        &self,
        user_id: &str,
        q: Option<&ListFactsOptions>,
        opts: Option<&RequestOptions>,
    ) -> Result<FactsPage, Error> {
        let mut params = Vec::new();
        if let Some(q) = q {
            if let Some(ts) = q.as_of.as_deref() {
                check_zoned("as_of", ts)?;
                params.push(("as_of".to_string(), ts.to_string()));
            }
            if let Some(limit) = q.limit {
                params.push(("limit".to_string(), limit.to_string()));
            }
            if let Some(cursor) = q.cursor.as_deref() {
                params.push(("cursor".to_string(), cursor.to_string()));
            }
        }
        let path = format!("/v1/users/{}/facts", encode_path_id(user_id));
        let (out, _, _) = self
            .send::<(), FactsPage>(Method::GET, &path, &params, None, true, false, true, opts)
            .await?;
        Ok(out)
    }

    pub async fn history(
        &self,
        user_id: &str,
        fact_id: &str,
        opts: Option<&RequestOptions>,
    ) -> Result<HistoryResponse, Error> {
        let path = format!("/v1/users/{}/history", encode_path_id(user_id));
        let params = vec![("fact_id".to_string(), fact_id.to_string())];
        let (out, _, _) = self
            .send::<(), HistoryResponse>(Method::GET, &path, &params, None, true, false, true, opts)
            .await?;
        Ok(out)
    }

    pub async fn get_request(&self, request_id: &str) -> Result<RequestStatusResponse, Error> {
        let path = format!("/v1/requests/{}", encode_path_id(request_id));
        let (out, _, _) = self
            .send::<(), RequestStatusResponse>(Method::GET, &path, &[], None, true, false, false, None)
            .await?;
        Ok(out)
    }

    pub async fn wait_for_request(
        &self,
        request_id: &str,
        interval: Duration,
        timeout: Duration,
    ) -> Result<RequestStatusResponse, Error> {
        let deadline = Instant::now() + timeout;
        loop {
            match self.get_request(request_id).await {
                Ok(st) => {
                    if st.status != "pending" || Instant::now() >= deadline {
                        return Ok(st);
                    }
                }
                Err(Error::Api(ref api)) if api.status == 404 && Instant::now() < deadline => {}
                Err(e) => return Err(e),
            }
            let rem = deadline.saturating_duration_since(Instant::now());
            if rem.is_zero() {
                return self.get_request(request_id).await;
            }
            tokio::time::sleep(interval.min(rem)).await;
        }
    }

    pub async fn delete_user(
        &self,
        user_id: &str,
        opts: Option<&RequestOptions>,
    ) -> Result<DeletionReceipt, Error> {
        let path = format!("/v1/users/{}", encode_path_id(user_id));
        let (out, _, _) = self
            .send::<(), DeletionReceipt>(Method::DELETE, &path, &[], None, true, true, true, opts)
            .await?;
        Ok(out)
    }

    pub async fn export_user(
        &self,
        user_id: &str,
        opts: Option<&RequestOptions>,
    ) -> Result<ExportResponse, Error> {
        let path = format!("/v1/users/{}/export", encode_path_id(user_id));
        let (out, _, _) = self
            .send::<(), ExportResponse>(Method::GET, &path, &[], None, true, false, true, opts)
            .await?;
        Ok(out)
    }

    pub async fn create_grant(
        &self,
        user_id: &str,
        req: &GrantRequest,
        opts: Option<&RequestOptions>,
    ) -> Result<GrantInfo, Error> {
        if let Some(ts) = req.expires_at.as_deref() {
            check_zoned("expires_at", ts)?;
        }
        let path = format!("/v1/users/{}/grants", encode_path_id(user_id));
        let (out, _, _) = self
            .send(Method::POST, &path, &[], Some(req), true, false, true, opts)
            .await?;
        Ok(out)
    }

    pub async fn list_grants(
        &self,
        user_id: &str,
        opts: Option<&RequestOptions>,
    ) -> Result<GrantsResponse, Error> {
        let path = format!("/v1/users/{}/grants", encode_path_id(user_id));
        let (out, _, _) = self
            .send::<(), GrantsResponse>(Method::GET, &path, &[], None, true, false, true, opts)
            .await?;
        Ok(out)
    }

    pub async fn revoke_grant(
        &self,
        user_id: &str,
        grant_id: &str,
        opts: Option<&RequestOptions>,
    ) -> Result<GrantInfo, Error> {
        let path = format!(
            "/v1/users/{}/grants/{}",
            encode_path_id(user_id),
            encode_path_id(grant_id)
        );
        let (out, _, _) = self
            .send::<(), GrantInfo>(Method::DELETE, &path, &[], None, true, false, true, opts)
            .await?;
        Ok(out)
    }

    pub async fn list_access(
        &self,
        user_id: &str,
        limit: Option<u32>,
        opts: Option<&RequestOptions>,
    ) -> Result<AccessResponse, Error> {
        let path = format!("/v1/users/{}/access", encode_path_id(user_id));
        let params: Vec<(String, String)> = limit
            .map(|l| vec![("limit".to_string(), l.to_string())])
            .unwrap_or_default();
        let (out, _, _) = self
            .send::<(), AccessResponse>(Method::GET, &path, &params, None, true, false, true, opts)
            .await?;
        Ok(out)
    }

    pub async fn status(&self) -> Result<StatusResponse, Error> {
        let (out, _, _) = self
            .send::<(), StatusResponse>(Method::GET, "/v1/status", &[], None, false, false, false, None)
            .await?;
        Ok(out)
    }

    pub async fn health(&self) -> Result<HealthResponse, Error> {
        let (out, _, _) = self
            .send::<(), HealthResponse>(Method::GET, "/health", &[], None, false, false, false, None)
            .await?;
        Ok(out)
    }

    #[allow(clippy::too_many_arguments)]
    async fn send<B: Serialize, T: DeserializeOwned>(
        &self,
        method: Method,
        path: &str,
        query: &[(String, String)],
        body: Option<&B>,
        auth: bool,
        is_write: bool,
        keyed: bool,
        opts: Option<&RequestOptions>,
    ) -> Result<(T, u16, Option<String>), Error> {
        let idem_key = if auth && keyed {
            Some(
                opts.and_then(|o| o.idempotency_key.clone())
                    .unwrap_or_else(|| format!("sdk_{}", Uuid::new_v4())),
            )
        } else {
            None
        };
        let as_user = opts.and_then(|o| o.as_user_id.as_deref());
        let url = format!("{}{}", self.base_url, path);
        let timeout = if is_write {
            self.write_timeout
        } else {
            self.timeout
        };

        let mut last_err: Option<Error> = None;
        for attempt in 0..=self.max_retries {
            if attempt > 0 {
                let wait = self.backoff(attempt, last_err.as_ref());
                tokio::time::sleep(wait).await;
            }
            let mut req = self
                .http
                .request(method.clone(), &url)
                .header("Accept", "application/json")
                .timeout(timeout);
            if !query.is_empty() {
                req = req.query(query);
            }
            if auth {
                req = req.bearer_auth(&self.api_key);
                if let Some(ref k) = idem_key {
                    req = req.header("Idempotency-Key", k);
                }
                if let Some(u) = as_user {
                    req = req.header("AINS-As-User", u);
                }
            }
            if let Some(b) = body {
                req = req.json(b);
            }

            let resp = match req.send().await {
                Ok(r) => r,
                Err(e) => {
                    last_err = Some(Error::Connection {
                        message: e.to_string(),
                        idempotency_key: idem_key.clone(),
                    });
                    continue;
                }
            };

            let status = resp.status().as_u16();
            let rid = resp
                .headers()
                .get("x-request-id")
                .and_then(|v| v.to_str().ok())
                .map(|s| s.to_string());
            let retry_after = resp
                .headers()
                .get("retry-after")
                .and_then(|v| v.to_str().ok())
                .and_then(parse_retry_after);
            let text = resp.text().await.unwrap_or_default();

            if (200..300).contains(&status) {
                let parsed: T =
                    serde_json::from_str(&text).map_err(|e| Error::InvalidResponse {
                        status,
                        message: e.to_string(),
                        request_id: rid.clone(),
                    })?;
                return Ok((parsed, status, idem_key));
            }

            let api_err = parse_api_error(status, rid, retry_after, idem_key.clone(), &text);
            if !api_err.is_retryable() {
                return Err(api_err);
            }
            last_err = Some(api_err);
        }

        Err(last_err.unwrap_or_else(|| Error::Connection {
            message: "request failed".to_string(),
            idempotency_key: idem_key,
        }))
    }

    fn backoff(&self, attempt: usize, last: Option<&Error>) -> Duration {
        if let Some(d) = last.and_then(|e| e.retry_after()) {
            return d.min(self.max_retry_delay);
        }
        let exp_ms = 500u64.saturating_mul(1u64 << (attempt.saturating_sub(1).min(4)));
        Duration::from_millis(exp_ms.min(8_000)).min(self.max_retry_delay)
    }
}

fn parse_api_error(
    status: u16,
    rid: Option<String>,
    retry_after: Option<Duration>,
    idempotency_key: Option<String>,
    body: &str,
) -> Error {
    #[derive(serde::Deserialize)]
    struct Env {
        error: Option<Inner>,
    }
    #[derive(serde::Deserialize)]
    struct Inner {
        code: Option<String>,
        message: Option<String>,
        request_id: Option<String>,
        status_url: Option<String>,
    }
    let parsed = serde_json::from_str::<Env>(body).ok().and_then(|e| e.error);
    let code = parsed
        .as_ref()
        .and_then(|i| i.code.clone())
        .unwrap_or_else(|| format!("http_{status}"));
    let message = parsed
        .as_ref()
        .and_then(|i| i.message.clone())
        .unwrap_or_else(|| format!("HTTP {status}"));
    let request_id = rid.or_else(|| parsed.as_ref().and_then(|i| i.request_id.clone()));
    let status_url = parsed.as_ref().and_then(|i| i.status_url.clone());
    let first_request_id = status_url
        .as_deref()
        .and_then(|u| u.rsplit("/v1/requests/").next())
        .map(|s| s.split(&['?', '#'][..]).next().unwrap_or(s).to_string())
        .filter(|s| !s.is_empty());

    Error::Api(Box::new(ApiError {
        status,
        code,
        message,
        request_id,
        retry_after,
        idempotency_key,
        status_url,
        first_request_id,
    }))
}

fn parse_retry_after(h: &str) -> Option<Duration> {
    let s = h.trim().parse::<f64>().ok()?;
    if s > 0.0 && s.is_finite() {
        Some(Duration::from_secs_f64(s))
    } else {
        None
    }
}

fn check_zoned(field: &str, val: &str) -> Result<(), Error> {
    let has_t = val.contains('T') || val.contains('t');
    let has_zone = val.ends_with('Z')
        || val.ends_with('z')
        || (val.len() >= 6
            && matches!(val.as_bytes()[val.len() - 6], b'+' | b'-')
            && val.as_bytes()[val.len() - 3] == b':');
    if !has_t || !has_zone {
        return Err(Error::InvalidInput(format!(
            "{field} must be an RFC 3339 time with a time zone (e.g. 2026-06-01T09:00:00Z), got {val:?}"
        )));
    }
    Ok(())
}

fn encode_path_id(id: &str) -> String {
    if !id.is_empty()
        && id
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'.' | b'_' | b':' | b'-'))
    {
        return id.to_string();
    }
    let mut out = String::with_capacity(id.len() * 3);
    for b in id.bytes() {
        if b.is_ascii_alphanumeric() || matches!(b, b'.' | b'_' | b'-' | b'~') {
            out.push(b as char);
        } else {
            out.push_str(&format!("%{b:02X}"));
        }
    }
    out
}
