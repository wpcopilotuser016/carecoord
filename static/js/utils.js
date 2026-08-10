// Toast notifications
export function toast(msg, type = 'info') {
  const root = document.getElementById('toast-root');
  if (!root) return;
  const el = document.createElement('div');
  el.className = `toast toast-${type}`;
  el.textContent = msg;
  root.appendChild(el);
  setTimeout(() => el.remove(), 3500);
}

// Create DOM element
export function el(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === 'class') node.className = v;
    else if (k.startsWith('on')) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v);
  }
  if (typeof children === 'string') node.textContent = children;
  else for (const c of children) node.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
  return node;
}

// Status badge
export function badge(status) {
  const map = {
    COMPLETED: 'ok', SUBMITTED: 'info', DRAFT: 'muted',
    FAILED: 'danger', PENDING_HUMAN_REVIEW: 'warn',
    ok: 'ok', degraded: 'warn', no_key: 'muted',
    booked: 'ok', sent: 'ok', covered: 'ok',
  };
  const cls = map[status] || 'muted';
  return `<span class="badge badge-${cls}">${status}</span>`;
}

// Format JSON for output box
export function pretty(obj) {
  return JSON.stringify(obj, null, 2);
}
