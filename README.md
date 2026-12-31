# AI News Radar — starter website

Static, responsive website with five category filters, search, a source directory and a manually maintained story feed. No paid APIs, backend, or database required. This is NOT a live automatic aggregator yet; no sample news is presented as real.

## Preview
Open index.html in your browser.

## Add an update
Edit data.js and add an object to STORIES, for example (replace all placeholders with verified information):
```
{category:'Model releases',title:'Your original headline',summary:'Your own short factual summary',source:'Publisher name',date:'2026-01-01',url:'https://publisher.example/article'}
```
Use one of the five exact category names. Verify facts, link directly to the original, and check source terms before use. Do not copy article text or images. Source links are navigation only; no automated collection is enabled.

## Free hosting with GitHub Pages
1. Create a free GitHub account and a public repository named ai-news-radar.
2. Upload the contents of this folder (index.html, style.css, data.js, app.js) to the repository root.
3. In Settings > Pages, choose Deploy from a branch, select main and /(root), then Save.
4. After deployment, GitHub shows the public URL, usually https://YOUR-USERNAME.github.io/ai-news-radar/ .
5. Edit data.js in GitHub to publish updates. No custom domain is required. GitHub Pages has usage limits and terms; review them before monetization.

## Next phase
Add an approved-source ingestion job and editorial review queue. Check each source's terms for automated access, storage and commercial use before enabling it. RSS availability alone does not grant reuse rights. Keep API keys server-side, never in these public files.
