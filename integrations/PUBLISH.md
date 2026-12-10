# Publishing the framework packages (owner runs these)

Published 2026-12-10 (UTC): npm `ains-brain-ai-sdk@0.1.0-beta.1` (tags beta, latest) and PyPI `crewai-ains-brain==0.1.0b1`; both installed from the registries and checked against a live key. Steps 1 and 2 below are done; step 3 is the Vercel listing.

| Package | Registry | Version | Directory |
|---|---|---|---|
| `ains-brain-ai-sdk` | npm | `0.1.0-beta.1` | `integrations/vercel-ai` |
| `crewai-ains-brain` | PyPI | `0.1.0b1` | `integrations/crewai` |
| `langchain-ains-brain` | PyPI | `0.1.0b1` | `integrations/langgraph` (not published yet: step 5, waits on the owner's PyPI step) |
| `ains-brain-openai-agents` | PyPI | `0.1.0b1` | `integrations/openai-agents` (not published yet: step 5, waits on the owner's PyPI step) |
| `ains-brain-mastra` | npm | `0.1.0-beta.1` | `integrations/mastra` (step 6) |
| `llama-index-tools-ains-brain` | PyPI | `0.1.0b1` | `integrations/llamaindex` (not published yet: step 5, waits on the owner's PyPI step) |

## Before

1. Publish both packages **before** this branch reaches `main`: `integrations/README.md` already tells people to install them.
2. The Vercel tools registry wants `docsUrl` to be our own AI SDK guide page. Today
   `dev-brain.ai-no-te.io/docs/integrations` has a "TypeScript / Vercel AI SDK" tab whose snippet uses the old
   `parameters` field (fails on `ai` 5+). Replace it with the install + `createAinsBrainTools` example from
   `integrations/vercel-ai/README.md` (console repo, `site/docs/integrations.mdx`), and the CrewAI tab with
   `pip install --pre crewai-ains-brain`.
3. The signup funnel does not record `?ref=` yet (LISTINGS.md): the links below attribute nothing until it does.

## 1. npm: `ains-brain-ai-sdk`

```bash
cd integrations/vercel-ai
npm ci && npm run typecheck && npm test      # 14 tests, no network
npm pack --dry-run                           # 5 files: LICENSE, README.md, dist/index.js, dist/index.d.ts, package.json
npm login                                    # the npm account that owns ains-brain
npm publish --access public --tag beta
npm view ains-brain-ai-sdk dist-tags         # expect beta: 0.1.0-beta.1 (ains-brain shows latest too)
```

Provenance is off for this package (it only works from CI). To get it, publish from a GitHub Actions job with
`npm publish --provenance` instead; the existing `publish.yml` has no job for this package, and a tag starting
with `v` would also start its `ains-brain` job.

## 2. PyPI: `crewai-ains-brain`

```bash
cd integrations/crewai
python3 -m venv .venv && . .venv/bin/activate
python3 -m pip install --upgrade build twine
python3 -m pip install . && python3 -m unittest discover -s tests   # 16 tests, no network
rm -rf dist build src/*.egg-info && python3 -m build                # sdist + wheel
python3 -m twine check dist/*
python3 -m twine upload dist/*     # user: __token__ ; password: a PyPI API token (type it at the prompt)
pip install --pre crewai-ains-brain==0.1.0b1                        # check from a fresh venv
```

## 3. Vercel AI SDK listing (two PRs to github.com/vercel/ai)

Rules (read 2026-12-09, `ops/marketing/listings/vercel-ai-sdk.md`): every commit signed; run `npm run fix`;
fill the PR template; test the page's example with the published package against a test key first.

### PR A: community provider page

Branch any name; title `docs: add AINS Brain community provider`. New file
`content/providers/05-community-providers/60-ains-brain.mdx` (check 60 is still the next free number):

````mdx
---
title: AINS Brain
description: Long-term memory per end user, with each fact's history and recall as of a past date.
---

# AINS Brain

[AINS Brain](https://brain.ai-no-te.io/?ref=vercel-ai-sdk) is a hosted memory API for your app's end users.
It keeps facts with their history: a newer fact replaces an older one, the older one stays on record, and
you can ask what was true on a date. Export and delete of one end user are free.

Status: public beta; storing, recall, `as_of`, corrections and history are in preview.

## Setup

```bash
npm install ains-brain ains-brain-ai-sdk ai zod
```

Get a test key (`ainsb_test_…`, free, no card) in the
[developer console](https://dev-brain.ai-no-te.io/?ref=vercel-ai-sdk). Test keys reach a sandbox with a demo person.

## Tools

```ts
import { AinsBrain } from 'ains-brain';
import { createAinsBrainTools } from 'ains-brain-ai-sdk';
import { generateText, stepCountIs } from 'ai';

const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY! });

const { text } = await generateText({
  model: yourModel,
  tools: createAinsBrainTools(brain, 'user-123'),
  stopWhen: stepCountIs(4),
  prompt: 'I moved to Tokyo. Where do I live?',
});
```

| Tool | Does |
|---|---|
| `remember_fact` | Stores what the end user said, with when it was said. |
| `recall_facts` | Returns facts that answer a question, each with its source sentence; `as_of` answers as things stood on a date. |
| `correct_fact` | `update`: it was true and no longer is. `never_true`: it was never right. |
| `fact_history` | Lists every change to one fact, oldest first. |

## References

- [Docs](https://dev-brain.ai-no-te.io/docs/integrations?ref=vercel-ai-sdk)
- [Fact sheet: limits, prices, what it does not do](https://brain.ai-no-te.io/facts.md?ref=vercel-ai-sdk)
- [Source](https://github.com/union-mate/ains-brain-sdk/tree/main/integrations/vercel-ai)
````

PR body:

```
## Background
AINS Brain is a hosted memory API for end users of AI apps. This adds its community provider page.

## Summary
Adds content/providers/05-community-providers/60-ains-brain.mdx, shaped like the Mem0 page.

## Contributor Credit
<owner's GitHub handle>

## End-to-End Verification
Ran the page's example with ains-brain-ai-sdk@0.1.0-beta.1 and ai@<version> against a test key; output: <paste>.

## Checklist
- [ ] All commits are signed
- [ ] Self-reviewed; npm run fix run
```

### PR B: tools registry entry

Branch `feat/add-tool-ains-brain`; title `feat(tools-registry): add AINS Brain`. Add to `content/tools-registry/registry.ts`
(set `docsUrl` to the AI SDK guide page from "Before" step 2 if it gets its own address):

```ts
{
  slug: 'ains-brain',
  name: 'AINS Brain',
  description: 'Long-term memory per end user: facts with their history, recall as of a past date, free export and delete.',
  packageName: 'ains-brain-ai-sdk',
  tags: ['memory'],
  apiKeyEnvName: 'AINS_BRAIN_API_KEY',
  installCommand: {
    pnpm: 'pnpm add ains-brain ains-brain-ai-sdk ai zod',
    npm: 'npm install ains-brain ains-brain-ai-sdk ai zod',
    yarn: 'yarn add ains-brain ains-brain-ai-sdk ai zod',
    bun: 'bun add ains-brain ains-brain-ai-sdk ai zod',
  },
  codeExample: `import { AinsBrain } from 'ains-brain';
import { createAinsBrainTools } from 'ains-brain-ai-sdk';
import { generateText, stepCountIs } from 'ai';

const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY! });
const { text } = await generateText({
  model: yourModel,
  tools: createAinsBrainTools(brain, 'user-123'),
  stopWhen: stepCountIs(4),
  prompt: 'I moved to Tokyo. Where do I live?',
});`,
  docsUrl: 'https://dev-brain.ai-no-te.io/docs/integrations?ref=vercel-ai-sdk',
  apiKeyUrl: 'https://dev-brain.ai-no-te.io/?ref=vercel-ai-sdk',
  websiteUrl: 'https://brain.ai-no-te.io/?ref=vercel-ai-sdk',
  npmUrl: 'https://www.npmjs.com/package/ains-brain-ai-sdk',
},
```

## 4. CrewAI listing

CrewAI's official route (read 2026-12-09, `ops/marketing/listings/crewai.md`) is our own PyPI package named
`crewai-<name>`, with no PR to the CrewAI repo. Step 2 is the whole listing: there is no directory of outside
tools to submit to. The PyPI page shows `integrations/crewai/README.md` as is (links carry `?ref=crewai`).

Text for our own pages or posts, if wanted:

```
crewai-ains-brain: CrewAI tools for AINS Brain, long-term memory per end user with each fact's history.
pip install --pre crewai-ains-brain   https://brain.ai-no-te.io/?ref=crewai
```

## 5 to 8. The framework packages of 2026-12-10 (workflow `publish-integrations.yml`)

The four packages publish from GitHub Actions, workflow `.github/workflows/publish-integrations.yml`: run it by
hand (Actions, "Publish framework integrations", Run workflow, pick the package) or push a tag
`integrations-<name>-v<version>`, where `<name>` is `mastra`, `langgraph`, `openai-agents` or `llamaindex`
and `<version>` must equal the package's version. Each job runs the package's own tests, builds it, and skips the
upload when that version is already on the registry. The listings for each are in `LISTINGS_2026-12-10.md`.

```bash
gh workflow run publish-integrations.yml -R union-mate/ains-brain-sdk --ref main -f package=mastra
gh workflow run publish-integrations.yml -R union-mate/ains-brain-sdk --ref main -f package=langgraph
gh workflow run publish-integrations.yml -R union-mate/ains-brain-sdk --ref main -f package=openai-agents
gh workflow run publish-integrations.yml -R union-mate/ains-brain-sdk --ref main -f package=llamaindex
```

### 5. PyPI (owner, once): add three pending publishers

The three PyPI projects do not exist yet, and Trusted Publishing can create a project only after its owner adds a
"pending publisher" for that name. Until then the three PyPI jobs fail at the upload step. On pypi.org, logged in as
the account that owns `ains-brain`:

1. Open https://pypi.org/manage/account/publishing/
2. Under "Add a new pending publisher", choose the **GitHub** tab and fill the form three times, once per row:

| PyPI Project Name | Owner | Repository name | Workflow name | Environment name |
|---|---|---|---|---|
| `langchain-ains-brain` | `union-mate` | `ains-brain-sdk` | `publish-integrations.yml` | (leave blank) |
| `ains-brain-openai-agents` | `union-mate` | `ains-brain-sdk` | `publish-integrations.yml` | (leave blank) |
| `llama-index-tools-ains-brain` | `union-mate` | `ains-brain-sdk` | `publish-integrations.yml` | (leave blank) |

3. Click "Add" after each row. The list on the same page then shows three pending publishers.

Then run the three PyPI jobs (the last three `gh workflow run` lines above). The first upload turns each pending
publisher into the project's normal trusted publisher; no API token is made or stored.

### 6. npm: `ains-brain-mastra`

Published by the `mastra` job with the repository secret `NPM_TOKEN`, provenance, and the `beta` dist-tag. The job
runs `npm ci`, `npm run typecheck`, `npm test` (15 tests, no network) and `npm pack --dry-run` first, on Node 24
(`@mastra/core` needs 22.13 or later). Check: `npm view ains-brain-mastra dist-tags`.

### After each

From a fresh venv (or an empty npm folder), install from the registry and run the README example once against a
test key:

```bash
pip install "langchain-ains-brain==0.1.0b1" langchain langgraph     # then the README's create_agent example
pip install "ains-brain-openai-agents==0.1.0b1"                     # then the README's Runner example
pip install "llama-index-tools-ains-brain==0.1.0b1"                 # then the README's FunctionAgent example
npm install ains-brain ains-brain-mastra@beta @mastra/core zod       # then the README's Agent example
```

The OpenAI Agents run matters most: its tools are strict, and the offline tests use a scripted model, so only a live
call shows that the API accepts the schemas (lengths are left out of them on purpose; `kind` uses `enum`).

Then update `dev-brain.ai-no-te.io/docs/integrations` (console repo, `site/docs/integrations.mdx`): one tab per
package with its install line and example, so the listings can point at our own docs.
