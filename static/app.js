/* ─── State ────────────────────────────────────────────────── */
const state = {
  activeTab: 0,
  newsLoading: false,
  postsLoading: false,
  posts: [],
};

/* ─── DOM refs ─────────────────────────────────────────────── */
const $ = (id) => document.getElementById(id);
const newsGrid       = $('news-grid');
const newsCount      = $('news-count');
const newsUpdated    = $('news-updated');
const tabBar         = $('tab-bar');
const tabPanels      = $('tab-panels');
const postsUpdated   = $('posts-updated');
const progressBar    = $('progress-bar');
const refreshAllBtn  = $('refresh-all');
const refreshNewsBtn = $('refresh-news');
const refreshPostsBtn= $('refresh-posts');

/* ─── Category → CSS class mapping ────────────────────────── */
function catClass(category) {
  const map = {
    'llm/models':        'cat-llm-models',
    'enterprise ai':     'cat-enterprise-ai',
    'ai policy':         'cat-ai-policy',
    'funding & m&a':     'cat-funding-ma',
    'dev tools':         'cat-dev-tools',
    'ai strategy':       'cat-ai-strategy',
    'platform updates':  'cat-platform-updates',
  };
  return map[(category || '').toLowerCase()] || 'cat-default';
}

/* ─── Skeleton helpers ─────────────────────────────────────── */
function newsSkeletons(count = 10) {
  return Array.from({ length: count }, () => `
    <div class="skeleton-card">
      <div class="sk sk-badge"></div>
      <div class="sk sk-title"></div>
      <div class="sk sk-title2"></div>
      <div class="sk sk-line"  style="margin-top:10px"></div>
      <div class="sk sk-line2"></div>
    </div>
  `).join('');
}

function postsSkeleton() {
  return `
    <div class="skeleton-post">
      ${Array.from({ length: 10 }, () => `
        <div class="sk sk-post-${['line','line','line2','line','line3','line2','line','line','line3','short'][Math.floor(Math.random()*10)]}" style="margin-bottom:10px"></div>
      `).join('')}
    </div>`;
}

/* ─── News rendering ───────────────────────────────────────── */
function renderNewsCards(articles) {
  if (!articles || articles.length === 0) {
    newsGrid.innerHTML = `
      <div class="error-state" style="grid-column:1/-1">
        <div class="error-icon">📭</div>
        <div class="error-msg">No articles found</div>
        <div class="error-sub">Try refreshing — Apify may have returned no results.</div>
      </div>`;
    newsCount.textContent = '0';
    return;
  }

  newsGrid.innerHTML = articles.map((a, i) => `
    <div class="news-card">
      <div class="card-top">
        <span class="card-rank">#${i + 1}</span>
        <span class="category-badge ${catClass(a.category)}">${escHtml(a.category || 'News')}</span>
      </div>
      <h3 class="card-title">${escHtml(a.title || '')}</h3>
      <p class="card-summary">${escHtml(a.summary || '')}</p>
      ${a.impact ? `
        <div class="card-impact">
          <span class="card-impact-icon">⚡</span>
          <span class="card-impact-text">${escHtml(a.impact)}</span>
        </div>` : ''}
      <div class="card-footer">
        <span class="card-source">
          <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>
          ${escHtml(a.source || '')}
          ${a.published_date && a.published_date !== 'Recent' ? `· ${escHtml(a.published_date)}` : ''}
        </span>
        ${a.url ? `
          <a class="card-link" href="${escAttr(a.url)}" target="_blank" rel="noopener">
            Read more
            <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>
          </a>` : ''}
      </div>
    </div>
  `).join('');

  newsCount.textContent = articles.length;
}

/* ─── Posts rendering ──────────────────────────────────────── */
function renderPosts(posts) {
  if (!posts || posts.length === 0) {
    tabBar.innerHTML = '';
    tabPanels.innerHTML = `
      <div class="error-state">
        <div class="error-icon">✍️</div>
        <div class="error-msg">No posts generated</div>
        <div class="error-sub">Try refreshing — Claude may have encountered an issue.</div>
      </div>`;
    return;
  }

  state.posts = posts;

  // Tabs
  tabBar.innerHTML = posts.map((p, i) => `
    <button class="tab-btn ${i === state.activeTab ? 'active' : ''}"
            data-tab="${i}"
            title="${escAttr(p.angle || '')}">
      ${escHtml(p.tab_label || `Post ${i + 1}`)}
      ${p.angle ? `<span class="tab-angle">${escHtml(truncate(p.angle, 45))}</span>` : ''}
    </button>
  `).join('');

  // Panels
  tabPanels.innerHTML = posts.map((p, i) => {
    const wordCount = (p.content || '').trim().split(/\s+/).length;
    return `
      <div class="post-panel ${i === state.activeTab ? 'active' : ''}" id="panel-${i}">
        <div class="post-meta">
          <div class="post-meta-item">
            <span class="post-meta-label">Source:</span>
            ${escHtml(p.news_reference || '—')}
          </div>
        </div>
        ${p.angle ? `
          <div class="post-angle-banner">
            <strong>Unique angle:</strong> ${escHtml(p.angle)}
          </div>` : ''}
        <div class="post-content-box" id="post-text-${i}">${escHtml(p.content || '')}</div>
        <div class="post-actions">
          <span class="word-count">${wordCount} words</span>
          <button class="copy-btn" data-post="${i}">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
            Copy to Clipboard
          </button>
        </div>
      </div>
    `;
  }).join('');

  // Tab click listeners
  tabBar.querySelectorAll('.tab-btn').forEach((btn) => {
    btn.addEventListener('click', () => switchTab(parseInt(btn.dataset.tab)));
  });

  // Copy button listeners
  tabPanels.querySelectorAll('.copy-btn').forEach((btn) => {
    btn.addEventListener('click', () => copyPost(parseInt(btn.dataset.post)));
  });
}

function switchTab(idx) {
  state.activeTab = idx;

  tabBar.querySelectorAll('.tab-btn').forEach((b, i) => {
    b.classList.toggle('active', i === idx);
  });
  tabPanels.querySelectorAll('.post-panel').forEach((p, i) => {
    p.classList.toggle('active', i === idx);
  });
}

/* ─── Copy to clipboard ────────────────────────────────────── */
async function copyPost(idx) {
  const text = (state.posts[idx] || {}).content || '';
  try {
    await navigator.clipboard.writeText(text);
    const btn = tabPanels.querySelector(`.copy-btn[data-post="${idx}"]`);
    if (btn) {
      btn.classList.add('copied');
      btn.innerHTML = `
        <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>
        Copied!`;
      setTimeout(() => {
        btn.classList.remove('copied');
        btn.innerHTML = `
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
          Copy to Clipboard`;
      }, 2000);
    }
    showToast('Post copied to clipboard');
  } catch {
    showToast('Copy failed — please select and copy manually');
  }
}

/* ─── Fetch functions ──────────────────────────────────────── */
async function fetchNews(force = false) {
  if (state.newsLoading) return;
  state.newsLoading = true;
  setLoading(true);
  refreshNewsBtn.disabled = true;
  refreshNewsBtn.classList.add('spinning');
  newsGrid.innerHTML = newsSkeletons(10);
  newsCount.textContent = '…';

  try {
    const url = force ? '/api/news?force=true' : '/api/news';
    const res = await fetch(url);
    if (!res.ok) throw new Error(`HTTP ${res.status}: ${await res.text()}`);
    const data = await res.json();

    if (data.error) throw new Error(data.error);
    renderNewsCards(data.articles || []);
    newsUpdated.textContent = formatTime(data.fetched_at) + (data.cached ? ' (cached)' : '');
  } catch (err) {
    console.error('News fetch error:', err);
    newsGrid.innerHTML = `
      <div class="error-state" style="grid-column:1/-1">
        <div class="error-icon">⚠️</div>
        <div class="error-msg">${escHtml(err.message)}</div>
        <div class="error-sub">Check your .env credentials and try again.</div>
      </div>`;
    newsCount.textContent = '!';
    showToast('News fetch failed: ' + err.message);
  } finally {
    state.newsLoading = false;
    setLoading(false);
    refreshNewsBtn.disabled = false;
    refreshNewsBtn.classList.remove('spinning');
  }
}

async function fetchPosts(force = false) {
  if (state.postsLoading) return;
  state.postsLoading = true;
  setLoading(true);
  refreshPostsBtn.disabled = true;
  refreshPostsBtn.classList.add('spinning');
  tabBar.innerHTML = skeletonTabs();
  tabPanels.innerHTML = postsSkeleton();

  try {
    const url = force ? '/api/posts?force=true' : '/api/posts';
    const res = await fetch(url);
    if (!res.ok) throw new Error(`HTTP ${res.status}: ${await res.text()}`);
    const data = await res.json();

    if (data.error) throw new Error(data.error);
    renderPosts(data.linkedin_posts || []);
    postsUpdated.textContent = formatTime(data.fetched_at) + (data.cached ? ' (cached)' : '');
  } catch (err) {
    console.error('Posts fetch error:', err);
    tabBar.innerHTML = '';
    tabPanels.innerHTML = `
      <div class="error-state">
        <div class="error-icon">⚠️</div>
        <div class="error-msg">${escHtml(err.message)}</div>
        <div class="error-sub">Check your .env credentials and try again.</div>
      </div>`;
    showToast('Posts generation failed: ' + err.message);
  } finally {
    state.postsLoading = false;
    setLoading(false);
    refreshPostsBtn.disabled = false;
    refreshPostsBtn.classList.remove('spinning');
  }
}

async function fetchAll(force = false) {
  if (state.newsLoading || state.postsLoading) return;

  state.newsLoading = true;
  state.postsLoading = true;
  setLoading(true);

  refreshAllBtn.disabled = true;
  refreshAllBtn.classList.add('spinning');
  refreshNewsBtn.disabled = true;
  refreshPostsBtn.disabled = true;

  newsGrid.innerHTML = newsSkeletons(10);
  newsCount.textContent = '…';
  tabBar.innerHTML = skeletonTabs();
  tabPanels.innerHTML = postsSkeleton();

  try {
    const url = force ? '/api/all?force=true' : '/api/all';
    const res = await fetch(url);
    if (!res.ok) throw new Error(`HTTP ${res.status}: ${await res.text()}`);
    const data = await res.json();

    const newsData  = data.news  || {};
    const postsData = data.posts || {};

    if (newsData.error) {
      newsGrid.innerHTML = `<div class="error-state" style="grid-column:1/-1"><div class="error-icon">⚠️</div><div class="error-msg">${escHtml(newsData.error)}</div></div>`;
      newsCount.textContent = '!';
    } else {
      renderNewsCards(newsData.articles || []);
      newsUpdated.textContent = formatTime(newsData.fetched_at) + (newsData.cached ? ' (cached)' : '');
    }

    if (postsData.error) {
      tabBar.innerHTML = '';
      tabPanels.innerHTML = `<div class="error-state"><div class="error-icon">⚠️</div><div class="error-msg">${escHtml(postsData.error)}</div></div>`;
    } else {
      renderPosts(postsData.linkedin_posts || []);
      postsUpdated.textContent = formatTime(postsData.fetched_at) + (postsData.cached ? ' (cached)' : '');
    }
  } catch (err) {
    console.error('Fetch all error:', err);
    showToast('Failed to load data: ' + err.message);
  } finally {
    state.newsLoading  = false;
    state.postsLoading = false;
    setLoading(false);
    refreshAllBtn.disabled   = false;
    refreshAllBtn.classList.remove('spinning');
    refreshNewsBtn.disabled  = false;
    refreshPostsBtn.disabled = false;
  }
}

/* ─── UI helpers ───────────────────────────────────────────── */
function skeletonTabs() {
  return ['Post 1', 'Post 2', 'Post 3'].map((label, i) => `
    <button class="tab-btn ${i === 0 ? 'active' : ''}" disabled>
      ${label}
      <span class="tab-angle"><span class="sk sk-badge" style="height:10px;width:80px;display:inline-block"></span></span>
    </button>`
  ).join('');
}

function setLoading(on) {
  progressBar.classList.toggle('loading', on);
}

let toastTimer;
function showToast(msg) {
  const t = $('toast');
  t.textContent = msg;
  t.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('show'), 3500);
}

function formatTime(iso) {
  if (!iso) return '';
  try {
    return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } catch { return ''; }
}

function truncate(str, n) {
  return str && str.length > n ? str.slice(0, n - 1) + '…' : str;
}

function escHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function escAttr(str) {
  return String(str).replace(/"/g, '%22').replace(/'/g, '%27');
}

/* ─── Event listeners ──────────────────────────────────────── */
refreshAllBtn.addEventListener('click',  () => fetchAll(true));
refreshNewsBtn.addEventListener('click', () => fetchNews(true));
refreshPostsBtn.addEventListener('click',() => fetchPosts(true));

/* ─── Boot ─────────────────────────────────────────────────── */
fetchAll(false);
