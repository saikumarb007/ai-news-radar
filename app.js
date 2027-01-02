const categories = ['All', 'Model releases', 'AI research', 'Business use cases', 'Incidents', 'Regulation'];
const PAGE_SIZE = 12;

let active = 'All';
let visibleCount = PAGE_SIZE;
let allStories = Array.isArray(STORIES) ? [...STORIES] : [];
let lastFetchedText = '';

const tabs = document.getElementById('tabs');
const feed = document.getElementById('feed');
const search = document.getElementById('search');

function el(tag, cls, txt) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (txt) n.textContent = txt;
  return n;
}

function link(url, label) {
  const a = el('a', '', label);
  try {
    const u = new URL(url);
    if (!['https:', 'http:'].includes(u.protocol)) return a;
    a.href = u.href;
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
  } catch {}
  return a;
}

function parseTimestamp(item) {
  if (item.published_raw) {
    const t = Date.parse(item.published_raw);
    if (!Number.isNaN(t)) return t;
  }
  if (item.date) {
    const t = Date.parse(item.date);
    if (!Number.isNaN(t)) return t;
  }
  return 0;
}

function formatPubDate(item) {
  const ts = parseTimestamp(item);
  if (ts > 0) {
    return new Date(ts).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  }
  return item.date || '';
}

function card(category, title, summary, url, label) {
  const c = el('article', 'card');
  c.append(el('div', 'category', category), el('h3', '', title));
  if (summary) c.append(el('p', 'meta', summary));
  c.append(link(url, label));
  return c;
}

function render() {
  tabs.replaceChildren();
  for (const cat of categories) {
    const b = el('button', cat === active ? 'active' : '', cat);
    b.type = 'button';
    b.setAttribute('aria-pressed', String(cat === active));
    b.onclick = () => {
      active = cat;
      visibleCount = PAGE_SIZE;
      render();
    };
    tabs.append(b);
  }

  const q = search.value.trim().toLowerCase();
  const matches = x => (active === 'All' || x.category === active) && Object.values(x).join(' ').toLowerCase().includes(q);
  const stories = allStories.filter(matches).sort((a, b) => parseTimestamp(b) - parseTimestamp(a));

  const heading = document.getElementById('heading');
  heading.textContent = active === 'All' ? 'Latest updates' : active;

  // Show "Latest fetch" timestamp badge right below or beside the heading
  let fetchBadge = document.getElementById('last-fetch-badge');
  if (!fetchBadge) {
    fetchBadge = el('div', 'last-fetch-badge');
    fetchBadge.id = 'last-fetch-badge';
    fetchBadge.style.cssText = 'font-size:0.85rem;color:#64748b;margin-top:4px;';
    heading.insertAdjacentElement('afterend', fetchBadge);
  }
  fetchBadge.textContent = lastFetchedText ? `Latest fetch: ${lastFetchedText}` : '';

  feed.replaceChildren();
  const shownStories = stories.slice(0, visibleCount);
  for (const s of shownStories) {
    const displayDate = formatPubDate(s);
    feed.append(card(s.category, s.title, [s.summary, s.source, displayDate].filter(Boolean).join(' · '), s.url, 'Read original →'));
  }

  if (!stories.length) {
    feed.append(el('div', 'empty', 'No published updates yet for this view. Explore the original sources below.'));
  }

  let loadMoreWrap = document.getElementById('load-more-wrap');
  if (!loadMoreWrap) {
    loadMoreWrap = el('div', 'load-more-wrap');
    loadMoreWrap.id = 'load-more-wrap';
    loadMoreWrap.style.cssText = 'text-align:center;margin:24px 0 36px;';
    feed.insertAdjacentElement('afterend', loadMoreWrap);
  }
  loadMoreWrap.replaceChildren();

  if (stories.length > visibleCount) {
    const remaining = stories.length - visibleCount;
    const btn = el('button', 'load-more-btn', `Load more updates (${remaining} remaining)`);
    btn.type = 'button';
    btn.style.cssText = 'padding:10px 20px;border-radius:8px;border:1px solid #cbd5e1;background:#fff;font-weight:600;cursor:pointer;';
    btn.onclick = () => {
      visibleCount += PAGE_SIZE;
      render();
    };
    loadMoreWrap.append(btn);
  }

  const directory = document.getElementById('directory');
  directory.replaceChildren();
  for (const s of SOURCES.filter(matches)) {
    directory.append(card(s.category, s.name, 'Official or original source directory', s.url, 'Visit source →'));
  }
  if (!directory.children.length) {
    directory.append(el('div', 'empty', 'No matching sources.'));
  }
}

async function loadDrafts() {
  try {
    const [draftsRes, metaRes] = await Promise.all([
      fetch('data/pending/drafts.json'),
      fetch('data/meta.json').catch(() => null)
    ]);

    if (draftsRes && draftsRes.ok) {
      const drafts = await draftsRes.json();
      if (Array.isArray(drafts)) {
        const existingUrls = new Set(allStories.map(s => s.url));
        const newItems = drafts.filter(d => d.url && !existingUrls.has(d.url));
        allStories = [...allStories, ...newItems];
      }
    }

    if (metaRes && metaRes.ok) {
      const meta = await metaRes.json();
      if (meta && meta.last_fetched) {
        lastFetchedText = new Date(meta.last_fetched).toLocaleString('en-IN', {
          dateStyle: 'medium',
          timeStyle: 'short'
        });
      }
    }
  } catch (err) {
    console.warn('Could not load drafts.json:', err);
  }
  render();
}

search.addEventListener('input', () => {
  visibleCount = PAGE_SIZE;
  render();
});

loadDrafts();
