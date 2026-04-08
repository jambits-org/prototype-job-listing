// SeaSearch shared app utilities
// Auto-detect API base: use current origin in production, localhost in dev
const API = (location.hostname === 'localhost' || location.hostname === '127.0.0.1')
  ? 'http://localhost:8000'
  : location.origin;

function getSession() {
  const s = localStorage.getItem('ss_session');
  if (!s) { window.location.href = '/'; return null; }
  return JSON.parse(s);
}

function requireRole(role) {
  const s = getSession();
  if (!s) return null;
  if (s.role !== role) {
    window.location.href = s.role === 'client' ? '/post-job.html' : '/dashboard.html';
    return null;
  }
  return s;
}

function logout() {
  localStorage.removeItem('ss_session');
  window.location.href = '/';
}

function switchRole() {
  const s = getSession();
  if (!s) return;
  const newRole = s.role === 'client' ? 'recruiter' : 'client';
  fetch(`${API}/users/by-role/${newRole}`)
    .then(r => r.json())
    .then(users => {
      if (!users.length) { alert('No user found for that role.'); return; }
      const u = users[0];
      localStorage.setItem('ss_session', JSON.stringify({
        id: u.id, name: u.name, role: u.role,
        company: u.company, avatar_initials: u.avatar_initials
      }));
      // Use replace so back-button doesn't loop, and force a full reload so
      // the new page reads the updated session from scratch
      const dest = newRole === 'client' ? '/post-job.html' : '/dashboard.html';
      window.location.replace(dest);
    })
    .catch(() => alert('Could not switch role. Is the server running?'));
}

// Inject role switcher bar into any page
function injectSwitcher(activeNav) {
  const s = getSession();
  if (!s) return;
  // Update avatar initials
  document.querySelectorAll('.tb-av, .nav-av, .sp-av').forEach(el => {
    el.textContent = s.avatar_initials || s.name.slice(0,2).toUpperCase();
  });
  document.querySelectorAll('.sp-name').forEach(el => el.textContent = s.name);
  document.querySelectorAll('.tb-greet b').forEach(el => el.textContent = s.name.split(' ')[0]);

  // Role switcher pill
  const pill = document.createElement('div');
  pill.style.cssText = 'position:fixed;bottom:20px;right:20px;z-index:9999;background:#1A1917;border:1px solid #3A3835;border-radius:8px;padding:8px 12px;display:flex;align-items:center;gap:8px;font-size:12px;color:#D4D0C8;font-family:"DM Sans",sans-serif;box-shadow:0 4px 20px rgba(0,0,0,.4)';
  pill.innerHTML = `
    <span style="color:#888">Role:</span>
    <strong style="color:#fff">${s.role === 'client' ? '🏢 Client' : '🔍 Recruiter'}</strong>
    <button onclick="switchRole()" style="font-size:11px;padding:3px 10px;border-radius:4px;border:1px solid #3A3835;background:transparent;color:#D4D0C8;cursor:pointer;font-family:inherit">Switch →</button>
    <button onclick="logout()" style="font-size:11px;padding:3px 10px;border-radius:4px;border:1px solid #3A3835;background:transparent;color:#888;cursor:pointer;font-family:inherit">Logout</button>
  `;
  document.body.appendChild(pill);
}

// Format currency
function fmtCurrency(val, currency = 'SGD') {
  if (!val) return '—';
  const n = parseInt(val);
  if (n >= 1000) return `${currency} ${(n/1000).toFixed(0)}K`;
  return `${currency} ${n}`;
}

// Time ago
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
  return `${Math.floor(days/7)}w ago`;
}

// Stage colors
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

// Score color
function scoreColor(score) {
  if (score >= 80) return '#1A4D1E';
  if (score >= 60) return '#7A3B0A';
  return '#7A1A1A';
}

// Company logo initials + color
function logoStyle(company) {
  const colors = [
    ['#E8F2FB','#0B4F8A'], ['#EAF4EB','#1A4D1E'], ['#EEE9FB','#2D1F6E'],
    ['#FDF0E8','#7A3B0A'], ['#FBE8E8','#7A1A1A'], ['#FDF8E1','#6B4F00'],
  ];
  const idx = (company || '').charCodeAt(0) % colors.length;
  return colors[idx];
}
