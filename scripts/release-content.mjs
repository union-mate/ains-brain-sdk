#!/usr/bin/env node
/**
 * Zero-cost release-to-content generator & optional Dev.to / Hashnode publisher.
 *
 * Generates ready-to-share developer marketing assets from a release tag/notes
 * with ZERO LLM API calls ($0 cost):
 *   - out/devto-article.md     (technical post with canonical_url -> brain.ai-no-te.io)
 *   - out/x-thread.txt         (concise 4-post X/Twitter developer thread)
 *   - out/linkedin-post.txt    (short engineering update)
 *   - out/community-draft.md   (Show HN / Reddit draft for 1-min human approval)
 *
 * If optional secrets are present in env, publishes drafts automatically:
 *   - DEVTO_API_KEY            -> creates article on dev.to (published: false by default, set PUBLISH_LIVE=1 to publish live)
 *   - HASHNODE_TOKEN + HASHNODE_PUB_ID -> creates draft on Hashnode
 */
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const tag = process.env.RELEASE_TAG || process.argv[2] || "v0.1.0";
const title = process.env.RELEASE_TITLE || `AINS Brain ${tag}: Dated Long-Term Memory for AI Agents`;
const notes = (process.env.RELEASE_NOTES || "").trim() ||
  "- Official SDKs for TypeScript (npm), Python (PyPI), Go, and Rust\n- Official MCP Server (`npx -y ains-brain-mcp`) for Claude, Cursor, Windsurf, and Antigravity\n- Point-in-time `as_of` recall, `update` vs `never_true` corrections, and 1-call GDPR export/delete";
const outDir = process.env.OUT_DIR || "release-kit";
const publishLive = process.env.PUBLISH_LIVE === "1";

mkdirSync(outDir, { recursive: true });

const articleBody = `AI agents break down as soon as a user's facts change over time: addresses move, plans upgrade, and mistakes need to be corrected without erasing audit trails.

**AINS Brain** is a hosted HTTPS memory API built around three primitives:
1. **Dated facts with verbatim sources** (\`POST /v1/memories\`) — every extracted fact links back to the exact sentence and timestamp it came from.
2. **Time-travel recall (\`as_of\`)** (\`POST /v1/recall\`) — query what was true *today* or at any past ISO-8601 date.
3. **Explicit corrections & privacy** — separate \`update\` (superseded, kept in history) from \`never_true\` (hidden everywhere), plus free 1-call JSON export and hard delete per end user.

## What's New in ${tag}

${notes}

## Try It in 30 Seconds (Free Sandbox, No Card)

### Option 1: MCP Server (Claude Desktop / Claude Code / Cursor / Windsurf / Antigravity)

\`\`\`json
{
  "mcpServers": {
    "ains-brain": {
      "command": "npx",
      "args": ["-y", "ains-brain-mcp"],
      "env": {
        "AINS_BRAIN_API_KEY": "ainsb_test_..."
      }
    }
  }
}
\`\`\`

### Option 2: TypeScript / Python / Go / Rust

\`\`\`bash
npm install ains-brain
# or: pip install --pre ains-brain
# or: go get github.com/union-mate/ains-brain-sdk/go@v0.1.0-beta.1
\`\`\`

\`\`\`typescript
import { AinsBrain } from "ains-brain";

const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY! });
await brain.retain({ user_id: "user-1", text: "We moved our office to Sydney." });
const res = await brain.recall({ user_id: "user-1", query: "Where is the office?" });
console.log(res.facts[0].fact, "— source:", res.facts[0].source_text);
\`\`\`

## Links

- Home & Fact Sheet: https://brain.ai-no-te.io
- Free Sandbox Key & Docs: https://dev-brain.ai-no-te.io/docs/quickstart
- Open-source SDKs & MCP Server: https://github.com/union-mate/ains-brain-sdk
`;

const devtoMd = `---
title: "${title.replace(/"/g, '\\"')}"
published: ${publishLive}
tags: ai, agents, mcp, api
canonical_url: https://brain.ai-no-te.io
---

${articleBody}`;

const xThread = `1/ Shipped ${tag} for AINS Brain — dated long-term memory for AI agents that remembers what changed and can show why.

Try it free in 30s (no card) with a sandbox key: https://dev-brain.ai-no-te.io

2/ What's included:
- Official MCP server: \`npx -y ains-brain-mcp\` (Claude, Cursor, Windsurf, Antigravity)
- SDKs for TypeScript (npm), Python (PyPI), Go, and Rust
- Agent skill: \`npx skills add union-mate/ains-brain-sdk\`

3/ Why it's different from plain vector memory:
- Every fact keeps its verbatim \`source_text\` + timestamp
- Query \`as_of\` any past date
- Separate \`update\` (changed) from \`never_true\` (wrong)
- 1-call free GDPR export & hard delete per end user

4/ Prepaid pay-as-you-go (no monthly subscription, zero overdraw).
Full fact sheet + neutral comparison: https://brain.ai-no-te.io/compare.md
SDKs & MCP repo: https://github.com/union-mate/ains-brain-sdk
`;

const linkedinPost = `We just shipped ${tag} of AINS Brain — dated long-term memory for AI agents.

When an agent remembers a user across weeks, flat text search mixes old facts with new ones. AINS Brain tracks every fact with its verbatim source sentence, timestamps changes so you can query \`as_of\` any past date, separates "changed" (\`update\`) from "was never true" (\`never_true\`), and provides free 1-call JSON export and hard deletion per end user.

Highlights in ${tag}:
${notes}

Connect any MCP client in one command (\`npx -y ains-brain-mcp\`) or install the TypeScript, Python, Go, or Rust SDKs.

Free sandbox key (no card): https://dev-brain.ai-no-te.io
Open-source SDKs & MCP server: https://github.com/union-mate/ains-brain-sdk
`;

const communityDraft = `# Show HN / Reddit Draft (${tag}) — Review & Post Manually

## Title Ideas
- Show HN: AINS Brain – Dated long-term memory API + MCP server for AI agents
- We built a bi-temporal memory API + MCP server for AI agents (as_of time travel, update vs never_true, free GDPR export/delete)

## Post Body
Hi folks,

We built AINS Brain (https://brain.ai-no-te.io) because most agent memory layers treat user facts like flat document chunks: when a user moves cities or corrects a hallucinated fact, old and new facts stay mixed together with no provenance.

What AINS Brain does:
- \`POST /v1/memories\` extracts dated facts tied to their verbatim \`source_text\`
- \`POST /v1/recall\` supports \`as_of\` timestamps so agents can ask what held on a specific past date
- \`POST /v1/corrections\` distinguishes \`update\` (was true, kept in history) from \`never_true\` (wrong, hidden everywhere)
- Cross-user sharing via revocable grants (\`AINS-As-User\`) with full access logs
- Free 1-call JSON export and hard delete per end user

In ${tag}, we added an official MCP server (\`npx -y ains-brain-mcp\`) alongside TypeScript, Python, Go, and Rust SDKs:
https://github.com/union-mate/ains-brain-sdk

You can try it with a free sandbox key (no credit card) at https://dev-brain.ai-no-te.io, and we publish a plain fact sheet + sourced comparison at https://brain.ai-no-te.io/compare.md.

Would love feedback on the API design and temporal edge cases!
`;

writeFileSync(join(outDir, "devto-article.md"), devtoMd, "utf8");
writeFileSync(join(outDir, "x-thread.txt"), xThread, "utf8");
writeFileSync(join(outDir, "linkedin-post.txt"), linkedinPost, "utf8");
writeFileSync(join(outDir, "community-draft.md"), communityDraft, "utf8");
console.log(`Generated release marketing kit in ${outDir}/ for ${tag}`);

// Optional free API auto-posting to Dev.to (creates draft unless PUBLISH_LIVE=1)
if (process.env.DEVTO_API_KEY) {
  const res = await fetch("https://dev.to/api/articles", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "api-key": process.env.DEVTO_API_KEY,
    },
    body: JSON.stringify({
      article: {
        title,
        published: publishLive,
        body_markdown: articleBody,
        tags: ["ai", "agents", "mcp", "api"],
        canonical_url: "https://brain.ai-no-te.io",
      },
    }),
  });
  const body = await res.text();
  if (!res.ok) throw new Error(`Dev.to API failed (${res.status}): ${body}`);
  console.log("Dev.to article created:", JSON.parse(body).url || "ok");
}

// Optional free API auto-posting to Hashnode (draft by default)
if (process.env.HASHNODE_TOKEN && process.env.HASHNODE_PUB_ID) {
  const mutation = publishLive
    ? `mutation PublishPost($input: PublishPostInput!) { publishPost(input: $input) { post { url } } }`
    : `mutation CreateDraft($input: CreateDraftInput!) { createDraft(input: $input) { draft { id } } }`;
  const input = {
    title,
    publicationId: process.env.HASHNODE_PUB_ID,
    contentMarkdown: articleBody,
    originalArticleURL: "https://brain.ai-no-te.io",
    tags: [{ slug: "ai", name: "AI" }, { slug: "api", name: "API" }],
  };
  const res = await fetch("https://gql.hashnode.com", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: process.env.HASHNODE_TOKEN,
    },
    body: JSON.stringify({ query: mutation, variables: { input } }),
  });
  const body = await res.text();
  if (!res.ok) throw new Error(`Hashnode API failed (${res.status}): ${body}`);
  console.log("Hashnode post synced:", body.slice(0, 200));
}
