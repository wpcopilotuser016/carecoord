import { getState, clearAuth } from './state.js';

async function request(method, path, body) {
  const { accessToken } = getState();
  const headers = {};
  if (accessToken) headers['Authorization'] = `Bearer ${accessToken}`;
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  const res = await fetch(path, { method, headers, body: body !== undefined ? JSON.stringify(body) : undefined });
  if (res.status === 401) { clearAuth(); location.hash = '#/login'; throw new Error('Session expired'); }
  if (!res.ok) {
    let msg = res.statusText;
    try { const d = await res.json(); msg = d.detail || msg; } catch {}
    throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg));
  }
  if (res.status === 204) return null;
  const text = await res.text();
  return text ? JSON.parse(text) : null;
}

export const api = {
  get:   (p)    => request('GET', p),
  post:  (p, b) => request('POST', p, b),
  put:   (p, b) => request('PUT', p, b),
  del:   (p)    => request('DELETE', p),
  postForm: (p, form) => {
    const { accessToken } = getState();
    const headers = accessToken ? { Authorization: `Bearer ${accessToken}` } : {};
    return fetch(p, { method: 'POST', headers, body: form }).then(r => r.json());
  },
};
