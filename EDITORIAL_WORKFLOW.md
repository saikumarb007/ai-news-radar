# AI News Radar — editorial workflow v1

## Safety model
- The collector only reads feeds explicitly marked `enabled: true` AND `terms_reviewed: true` in `sources.json`.
- The collector stores item metadata and direct links only. It does not fetch article pages, copy article bodies, descriptions, images, or full text.
- New items go to `data/pending/drafts.json`, never to the public story feed.
- The scheduled workflow opens/updates a **draft pull request**. It does not merge it.
- A human must verify the source, write an original summary, remove duplicates/unsupported claims, and publish through a separate deliberate edit to the public `data.js` feed.

## Step 1 — install these files
Copy the `.github` folder, `scripts` folder, `sources.json`, `data/pending/drafts.json`, and this file into the root of the existing `ai-news-radar` repository. Do not replace the existing website files.

## Step 2 — allow Actions to open pull requests
In GitHub: repository **Settings → Actions → General → Workflow permissions**. Enable **Allow GitHub Actions to create and approve pull requests** (or the equivalent create-pull-request permission option shown). Save.

## Step 3 — configure sources carefully
Edit `sources.json`. Add only feeds whose publisher terms and intended use have been reviewed. For each source, set `enabled` and `terms_reviewed` to `true` only after checking automated access, retention, linking, and commercial-use terms. RSS availability is not a licence. Keep uncertain sources disabled or obtain permission.

Example structure:
```json
{
  "name": "Publisher / official blog name",
  "feed_url": "https://publisher.example/rss.xml",
  "category": "Model releases",
  "enabled": true,
  "terms_reviewed": true,
  "notes": "Terms URL and date reviewed; permitted metadata-only feed use."
}
```

Use one of exactly these categories: `Model releases`, `AI research`, `Business use cases`, `Incidents`, `Regulation`.

## Step 4 — run a test
Open **Actions → Collect AI news drafts → Run workflow**. The example source is disabled, so the first run should safely add zero items. This verifies the workflow without contacting a publisher.

## Step 5 — review and publish
When enabled sources produce candidates, open the draft PR. Review each candidate. Write your own summary based on verified facts and cite/link the original source. Do not merge the collector PR expecting it to publish: pending drafts are intentionally not displayed on the site. After editorial approval, add approved entries to the public `STORIES` array in `data.js` on `main`, following the existing schema. GitHub Pages then deploys the public change.

## Troubleshooting
- If no PR appears: check Actions run logs and repository Actions permissions.
- If a feed fails: verify the feed URL and whether it is publicly accessible; do not bypass access controls.
- Scheduled runs use UTC and GitHub may delay scheduled workflows. You can run manually from Actions.
- Public-repository scheduled workflows can be disabled after 60 days without repository activity; re-enable them in Actions if needed.
