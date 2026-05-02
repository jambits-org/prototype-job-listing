// PlaceBoard shared app utilities
// API base: always use current origin since backend serves the frontend
const API = location.origin;

// ── Prototype corner ribbon (top-right, diagonal — no layout impact) ──────────
(function() {
  const wrap = document.createElement('div');
  wrap.style.cssText = 'position:fixed;top:0;right:0;width:160px;height:160px;overflow:hidden;z-index:99999;pointer-events:none';
  wrap.innerHTML = `
    <div style="
      position:absolute;
      top:32px;right:-42px;
      width:170px;
      background:#B85C1A;
      color:#fff;
      text-align:center;
      padding:7px 0 5px;
      font-family:'DM Mono',monospace,sans-serif;
      font-size:10px;
      font-weight:700;
      letter-spacing:.08em;
      text-transform:uppercase;
      transform:rotate(45deg);
      transform-origin:center;
      box-shadow:0 2px 8px rgba(0,0,0,.25);
      pointer-events:all;
      cursor:pointer;
      line-height:1.3;
    " onclick="window.open('https://jambits.io','_blank')" title="Prototype — Built by jambits.io">
      PROTOTYPE<br>
      <span style="font-size:8px;font-weight:400;opacity:.85;letter-spacing:.04em">jambits.io</span>
    </div>`;
  document.body.appendChild(wrap);
})();

// ── Session (cookie-based, server-validated) ──────────────────────────────────

let _currentUser = null;

async function fetchMe() {
  try {
    const res = await fetch(`${API}/auth/me`, { credentials: 'include' });
    if (!res.ok) return null;
    _currentUser = await res.json();
    return _currentUser;
  } catch { return null; }
}

function getUser() { return _currentUser; }

async function requireAuth(allowedRoles, redirectTo) {
  const user = await fetchMe();
  if (!user) { window.location.href = redirectTo || '/login'; return null; }
  if (user.status === 'pending_approval') {
    window.location.href = user.role === 'admin' ? '/admin-pending' : '/pending';
    return null;
  }
  if (user.status === 'rejected' || user.status === 'deactivated') {
    window.location.href = user.role === 'admin' ? '/admin-login' : '/login';
    return null;
  }
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    if (user.role === 'admin') { window.location.href = '/admin-dashboard'; }
    else { window.location.href = '/dashboard'; }
    return null;
  }
  return user;
}

async function logout() {
  try { await fetch(`${API}/auth/logout`, { method: 'POST', credentials: 'include' }); } catch {}
  window.location.href = '/';
}

// ── API helpers ───────────────────────────────────────────────────────────────

async function apiGet(path) {
  const res = await fetch(`${API}${path}`, { credentials: 'include' });
  if (res.status === 401) { window.location.href = '/login'; return null; }
  if (!res.ok) throw new Error((await res.json()).detail || 'API error');
  return res.json();
}

async function apiPost(path, body) {
  const res = await fetch(`${API}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify(body),
  });
  if (res.status === 401) { window.location.href = '/login'; return null; }
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || 'API error');
  }
  return res.json();
}

// ── Formatting ────────────────────────────────────────────────────────────────

function fmtCurrency(val, currency = 'SGD') {
  if (!val) return '—';
  const n = parseInt(val);
  if (n >= 1000) return `${currency} ${(n / 1000).toFixed(0)}K`;
  return `${currency} ${n}`;
}

function timeAgo(isoStr) {
  if (!isoStr) return '—';
  const diff = Date.now() - new Date(isoStr).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  const days = Math.floor(hrs / 24);
  if (days === 1) return 'Yesterday';
  if (days < 7) return `${days} days ago`;
  return `${Math.floor(days / 7)}w ago`;
}

const STAGE_COLORS = {
  sourced: '#888780',
  screened: '#B85C1A',
  interviewed: '#1A6DB5',
  offered: '#2E7D33',
  hired: '#2E7D33',
};

const STAGE_LABELS = {
  sourced: 'Sourced',
  screened: 'Screened',
  interviewed: 'Interviewed',
  offered: 'Offered',
  hired: 'Hired',
};

function scoreColor(score) {
  if (score >= 80) return '#1A4D1E';
  if (score >= 60) return '#7A3B0A';
  return '#7A1A1A';
}

function logoStyle(company) {
  const colors = [
    ['#E8F2FB', '#0B4F8A'], ['#EAF4EB', '#1A4D1E'], ['#EEE9FB', '#2D1F6E'],
    ['#FDF0E8', '#7A3B0A'], ['#FBE8E8', '#7A1A1A'], ['#FDF8E1', '#6B4F00'],
  ];
  const idx = (company || '').charCodeAt(0) % colors.length;
  return colors[idx];
}

// ── Nav injection ─────────────────────────────────────────────────────────────

function injectNav(user, activePage) {
  if (!user) return;
  // Update avatar initials wherever present
  document.querySelectorAll('.tb-av, .nav-av, .sp-av').forEach(el => {
    el.textContent = user.avatar_initials || user.name.slice(0, 2).toUpperCase();
  });
  document.querySelectorAll('.sp-name').forEach(el => el.textContent = user.name);
  document.querySelectorAll('.tb-greet b').forEach(el => el.textContent = user.name.split(' ')[0]);
}
