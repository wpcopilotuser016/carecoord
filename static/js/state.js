// Minimal state — token + user info
let _state = {
  accessToken: localStorage.getItem('cc_token') || '',
  me: JSON.parse(localStorage.getItem('cc_me') || 'null'),
};

export const getState = () => _state;

export function setAuth(token, me) {
  _state = { ..._state, accessToken: token, me };
  localStorage.setItem('cc_token', token);
  localStorage.setItem('cc_me', JSON.stringify(me));
}

export function clearAuth() {
  _state = { ..._state, accessToken: '', me: null };
  localStorage.removeItem('cc_token');
  localStorage.removeItem('cc_me');
}

export const isLoggedIn = () => Boolean(_state.accessToken);
