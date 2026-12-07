# n8n + AINS Brain

Give any **n8n** AI workflow persistent, dated per-user memory without hosting a vector database.

## Setup (60 seconds)

1. Get a free sandbox key (`ainsb_test_...`, no card) at [dev-brain.ai-no-te.io](https://dev-brain.ai-no-te.io).
2. In n8n, create a **Header Auth** credential:
   - **Name:** `Authorization`
   - **Value:** `Bearer ainsb_test_...` (or `Bearer ainsb_live_...`)
3. Import [`ains-brain-memory.n8n.json`](./ains-brain-memory.n8n.json) via **Workflows → Import from File**, select your credential on both AINS Brain nodes, and connect your AI Agent node between **AINS Brain Recall** and **AINS Brain Retain**.

### Send a test request

```bash
curl -X POST http://localhost:5678/webhook-test/ains-brain-agent \
  -H "Content-Type: application/json" \
  -d '{"user_id": "customer-42", "message": "Please ship all future orders to Tokyo."}'
```
