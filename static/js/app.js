import {getState, setAuth, clearAuth, isLoggedIn } from './state.js';
import { api } from './api.js';
import { route, start, navigate, currentPath } from './router.js';
import { toast } from './utils.js';
import { render as renderPatients } from './pages/patients.js';
import { render as renderReferrals } from './pages/referrals.js';
import { render as renderChat } from './pages/chat.js';
import { render as renderAnalytics } from './pages/analytics.js';

const NAV = [
    { path: '/patients', label: 'Patients', icon: '', roles: ['provider', 'coordinator', 'admin', 'auditor', 'specialist'] },
    { path: '/referrals', label: 'Referrals', icon: '', roles: null },
    { path: '/chat', label: 'AI Chat', icon: '', roles: null },
    { path: '/analytics', label: 'Analytics', icon: '', roles: ['coordinator', 'admin', 'auditor'] },
];


// ── DOM refs ──────────────────────────────────────────────────────────────────
const authScreen = document.getElementById('auth-screen');
const shell      = document.getElementById('shell');
const viewEl     = document.getElementById('view');
const navEl      = document.getElementById('nav');
const userCardEl = document.getElementById('user-card');
const healthEl   = document.getElementById('health-dot');
const pageTitleEl= document.getElementById('page-title');
const loginForm  = document.getElementById('login-form');
const loginError = document.getElementById('login-error');

// ── Login ─────────────────────────────────────────────────────────────────────
loginForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  loginError.classList.add('hidden');
  const username = document.getElementById('login-username').value;
  const password = document.getElementById('login-password').value;
  try {
    const data = await api.post('/auth/login', { username, password });
    setAuth(data.access_token, { username: data.username, role: data.role });
    showShell();
    navigate(defaultPath(data.role));
  } catch(err) {
    loginError.textContent = err.message;
    loginError.classList.remove('hidden');
  }
});

function defaultPath(role) {
  if (role === 'patient') return '/referrals';
  if (role === 'auditor') return '/analytics';
  return '/patients';
}

// ── Auth gate ─────────────────────────────────────────────────────────────────
function showShell() {
  authScreen.classList.add('hidden');
  shell.classList.remove('hidden');
  buildNav();
  buildUserCard();
  pollHealth();
}

function showLogin() {
  shell.classList.add('hidden');
  authScreen.classList.remove('hidden');
}

window.logout = () => { clearAuth(); showLogin(); };

// ── Nav ───────────────────────────────────────────────────────────────────────
function buildNav() {
  const { me } = getState();
  navEl.innerHTML = '';
  for (const item of NAV) {
    if (item.roles && !item.roles.includes(me?.role)) continue;
    const a = document.createElement('a');
    a.href = '#' + item.path;
    a.className = 'nav-item';
    a.innerHTML = `<span class="nav-icon">${item.icon}</span><span>${item.label}</span>`;
    navEl.appendChild(a);
  }
}

function buildUserCard() {
  const { me } = getState();
  if (!me) return;
  const initials = me.username.slice(0, 2).toUpperCase();
  userCardEl.innerHTML = `
    <div class="user-info">
      <div class="avatar">${initials}</div>
      <div>
        <div class="user-name">${me.username}</div>
        <div class="user-role">${me.role}</div>
      </div>
    </div>
    <button class="btn-secondary btn-sm btn-full" onclick="logout()">Log out</button>`;
}

// ── Health poll ───────────────────────────────────────────────────────────────
function pollHealth() {
  fetch('/health').then(r => {
    healthEl.className = 'health-dot ' + (r.ok ? 'ok' : 'down');
    healthEl.textContent = r.ok ? '● API online' : '● API degraded';
  }).catch(() => {
    healthEl.className = 'health-dot down';
    healthEl.textContent = '● API unreachable';
  });
  setTimeout(pollHealth, 30000);
}

// ── Routes ────────────────────────────────────────────────────────────────────
route('/patients',  async () => renderPatients());
route('/referrals', async (p) => renderReferrals(p));
route('/chat',      async () => renderChat());
route('/analytics', async () => renderAnalytics());
route('/', async () => {
  const { me } = getState();
  navigate(defaultPath(me?.role || 'coordinator'));
  return '';
});

// ── Start ─────────────────────────────────────────────────────────────────────
if (isLoggedIn()) {
  showShell();
  start(viewEl, (path) => {
    // update active nav + page title
    document.querySelectorAll('.nav-item').forEach(el => {
      el.classList.toggle('active', path.startsWith(el.getAttribute('href').slice(1)));
    });
    const item = NAV.find(n => path.startsWith(n.path));
    if (pageTitleEl && item) pageTitleEl.textContent = item.label;
  });
  navigate(currentPath() === '/' ? defaultPath(getState().me?.role) : currentPath());
} else {
  showLogin();
  // Still start router so navigating to #/login etc. doesn't break
  start(viewEl, () => {});
}
