# Weekly articles

One use-case article a week goes out on Dev.to from `content/queue/`, with no one writing it that week.

## How it works

- `content/queue/YYYY-MM-DD-<slug>.md`: one article per file. The date in the name is its `publish_on`.
- `.github/workflows/content-queue.yml` runs every Tuesday at 00:00 UTC. It publishes the oldest article whose
  `publish_on` is today or earlier and that has no `published_url`, then commits the Dev.to URL back into the file.
  One article per run.
- It never posts the same article twice. An article with a `published_url` is skipped. Before posting, the run also
  reads the account's own Dev.to articles: if one already has the same title (a run that posted but could not commit),
  it records that URL instead of posting again. If an unpublished draft has the same title, the run stops and posts
  nothing.
- It calls the Dev.to API the way `scripts/release-content.mjs` does (`POST https://dev.to/api/articles`, header
  `api-key`), with the same `DEVTO_API_KEY` repository secret.
- An article that breaks the rules below is never posted: the run fails instead.
- If the URL cannot be committed, nothing is lost: the next run finds the article on Dev.to, records it, and posts the
  next due one. At most one new article per run.

## Letting the run commit to main

`main` requires status checks (mcp, ts, python, go, rust). GitHub refuses a direct push of a commit that has not passed
them, so the workflow's own token cannot commit the URL. Admins may bypass the checks (they are not enforced for
admins), so the run commits with a token of a repository admin when one is set:

1. On GitHub, Settings > Developer settings > Personal access tokens > Fine-grained tokens > Generate new token, as a
   repository admin. Repository access: only `union-mate/ains-brain-sdk`. Permissions: Contents, read and write.
2. In the repository, Settings > Secrets and variables > Actions > New repository secret: name `CONTENT_PUSH_TOKEN`,
   value the token.

Without it, articles still go out once a week; the job fails at "Record the published URL" and the URLs stay out of
the files.

## Front matter

```yaml
---
title: "Your support agent still ships to the old address"
tags: ai, agents, memory, typescript   # 1 to 4 Dev.to tags: lowercase letters and digits
canonical_url: ""                      # empty: Dev.to is the original
publish_on: 2026-12-15                 # same date as the file name
---
```

The run adds `published_url` and `devto_id` after publishing. Set `canonical_url` only when the same text was
published first somewhere else; pointing it at a page with different text tells search engines to skip the article.

## Rules (checked by `node scripts/content-queue.mjs check`)

- 600 words of prose at least, 900 words with code at most.
- A code sample that uses the published packages (`ains-brain`, `ains-brain-ai-sdk`, `crewai-ains-brain`), with call
  shapes copied from the repository's own examples and READMEs. Never a field they do not show.
- The link `https://dev-brain.ai-no-te.io/?ref=devto-<slug>`.
- No names of other products, suppliers or engines, no test scores, no claim that languages other than English work,
  no invented customers or numbers, and never the words in `BANNED` (`scripts/content-queue.mjs`).

## Commands

```bash
node --test scripts/content-queue.test.mjs              # offline tests, no key, no network
node scripts/content-queue.mjs check                    # every queued article against the rules
DRY_RUN=1 node scripts/content-queue.mjs publish        # what would be posted today; posts and changes nothing
TODAY=2026-12-15 DRY_RUN=1 node scripts/content-queue.mjs publish
```

From the Actions tab, "Weekly article (Dev.to)" > Run workflow runs a dry run by default; untick `dry_run` to publish
the next due article now.

## Adding articles

Add a file `content/queue/<date>-<slug>.md` dated after the last one, run `check`, and merge it to `main`. The queue
holds the first six, one a week from 2026-12-15:

| publish_on | slug | package in the sample |
|---|---|---|
| 2026-12-15 | support-agent | `ains-brain` (TypeScript) |
| 2026-12-22 | ai-tutor | `ains-brain` (Python) |
| 2026-12-29 | ai-companion | `ains-brain-ai-sdk` |
| 2027-01-05 | sales-call-notes | `crewai-ains-brain` |
| 2027-01-12 | game-npc-memory | `ains-brain` (TypeScript) |
| 2027-01-19 | booking-assistant | `ains-brain` (Python) |

When the queue runs dry, the weekly run finds nothing due and does nothing.

## Zenn (later)

Zenn publishes from a GitHub repository linked to a Zenn account. What its docs say (read 2026-12-10):

- Link the repository once from the Zenn dashboard, "Deploy from GitHub" (`https://zenn.dev/dashboard/deploys`), and
  allow Zenn's GitHub app on that one repository. At most two repositories can be linked. The branch Zenn deploys
  from can be chosen in the repository settings tab. Source: https://zenn.dev/zenn/articles/connect-to-github
- Every push to that branch deploys; a merged pull request does too. A commit message with `[skip ci]` or
  `[ci skip]` does not deploy. Deleting a file does not delete the article on Zenn: delete it in the dashboard as
  well. Source: https://zenn.dev/zenn/articles/connect-to-github
- Articles are `articles/<slug>.md` at the root of the repository (a subfolder does not deploy). The slug is 12 to 50
  characters of `a-z`, `0-9`, `-` and `_`. Front matter: `title`, `emoji`, `type` (`"tech"` or `"idea"`), `topics`,
  `published` (`false` keeps a draft), and optionally `published_at` (`YYYY-MM-DD hh:mm`, Japan time) to schedule an
  article. Source: https://zenn.dev/zenn/articles/zenn-cli-guide
- The docs name no canonical URL field.

Because Zenn needs `articles/` at the root, use a separate repository rather than this SDK repository.

### Setting it up (the owner, once)

1. Create a repository for Zenn, for example `union-mate/ains-brain-zenn` (empty is fine).
2. On Zenn, open https://zenn.dev/dashboard/deploys, choose to link a repository, pick "Only select repositories",
   select that repository, and approve. Choose the branch Zenn deploys from (`main`).
3. Make a Zenn copy of a queued article and push it:

   ```bash
   node scripts/content-queue.mjs zenn content/queue/2026-12-15-support-agent.md ../ains-brain-zenn
   # writes ../ains-brain-zenn/articles/ains-brain-support-agent.md with published: false and ?ref=zenn-<slug>
   ```

   A copy starts as a draft (`published: false`). Read it on Zenn, then set `published: true` (or add `published_at`)
   and push to publish. Zenn's readers mostly read Japanese: a translated article belongs in that repository, written
   for it, when there is one.
