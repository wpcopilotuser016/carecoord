// Simple hash-based router
const _routes = {};
let _current = null;

export function route(path, handler) {
  _routes[path] = handler;
}

export function navigate(path) {
  location.hash = '#' + path;
}

export function currentPath() {
  const raw = location.hash.slice(1).split('?')[0];
  return '/' + raw.replace(/^\/+|\/+$/g, '') || '/';
}

export function start(viewEl, onNav) {
  async function dispatch() {
    const path = currentPath();
    _current = path;
    onNav(path);
    // Try exact match first, then prefix
    let handler = _routes[path];
    if (!handler) {
      for (const [p, h] of Object.entries(_routes)) {
        if (path.startsWith(p + '/')) { handler = h; break; }
      }
    }
    handler ? viewEl.innerHTML = await handler(path) : viewEl.innerHTML = `<div class="card"><p>Page not found: ${path}</p></div>`;
  }
  window.addEventListener('hashchange', dispatch);
  dispatch();
}
