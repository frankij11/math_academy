/* ============================================================================
   api.js — tiny fetch wrapper used by practice.js and any future client code.
   Session is cookie-based (Flask session), so credentials:'same-origin' is
   enough — no need to manage tokens client-side.
   ============================================================================ */

window.api = (function () {
  async function request(url, options = {}) {
    const opts = {
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    };
    const res = await fetch(url, opts);
    if (!res.ok) {
      let payload = null;
      try { payload = await res.json(); } catch (_) {}
      const msg = (payload && payload.error) || `Request failed (${res.status})`;
      const err = new Error(msg);
      err.status = res.status;
      err.payload = payload;
      throw err;
    }
    return res.json();
  }

  return {
    get: (url) => request(url, { method: "GET" }),
    post: (url, body) => request(url, { method: "POST", body: JSON.stringify(body || {}) }),
  };
})();
