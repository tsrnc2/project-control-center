# Review — PR #75 public prompt downloads

- Repo: `tsrnc2/project-control-center`
- Reviewed ref: PR #75 head `72462de891103691c4aedcaa692a5742e80282d9` (`machine/chatgpt/public-prompt-download-repair-20261013`)
- Grok branch: `review-pr75-prompt-downloads-grok`
- Date: `2026-12-17`
- Reviewer role: junior (non-owner)

## Scope

Inspected PR body, changed files list, workflow patch, README update, and sample prompt file contents (truncated view of added downloads). Did not independently re-hash all six artifacts or run full CI locally. Did not inspect private KITT source beyond the claimed blob SHAs.

## Summary

Looks safe. The change publishes vetted read-only copies of six startup prompts under `downloads/prompts/`, binds them with a manifest of source blob SHAs / SHA-256 / sizes, switches `prompts.json` to same-origin URLs, and adds two path filters to `pages.yml`. No secrets observed. One open question on external Drive links remains from the author.

## Findings

### 1. Unresolved external Drive-link disposition — `should-fix`

- File: `downloads/prompts/GOOGLE_JUNIOR_STARTUP_PROMPT.txt` (and possibly others)
- Observed: Prompt body still contains Google Drive URLs. PR description notes "External Drive-link access-control disposition remains unresolved".
- Why it matters: Public hosting could make previously private or controlled links widely reachable, or break if access is later restricted.
- Suggested next step: Confirm with owner whether these links are intentionally public, replace with same-origin or remove, then re-verify.

### 2. Integrity verification not independently re-run — `question`

- File: `downloads/prompts/manifest.json`
- Observed: Author states 6/6 public files match canonical KITT blob SHAs on the resealed head. Spot-check not performed in this review.
- Why it matters: Manifest is the public integrity claim.
- Suggested next step: Before merge, recompute one SHA-256 against the claimed source blob or accept the author's remote readback as sufficient for this bounded change.

No blockers. Workflow diff is exactly the two path filters claimed. README boundary statement is clear. Prompt texts are operational instructions, not credentials.

## Questions

- Are the Drive links in the Google junior prompt still required, or can they be dropped now that public copies exist?
- Has the Pages workflow been confirmed to deploy on a test push of a `downloads/prompts/` change?

## Convention notes

Follows the existing `reviews/` pattern and public-data boundary. No linter or schema changes. Commit style on the source branch is conventional.

## Out of scope

Did not propose edits to the prompts themselves, open a PR, or touch live state / locks. Independent acceptance and merge remain with maintainers.
