/**
 * api.js — centralised fetch wrapper for AI Task Manager REST API
 * Automatically attaches the JWT Bearer token from localStorage.
 * Handles 401 → redirect to login.
 */

const BASE = '';  // same origin

function getToken() {
  return localStorage.getItem('access_token');
}

async function apiFetch(url, options = {}) {
  const token = getToken();
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const response = await fetch(BASE + url, { ...options, headers });

  // Try to refresh on 401
  if (response.status === 401) {
    const refreshed = await tryRefresh();
    if (refreshed) {
      headers['Authorization'] = `Bearer ${getToken()}`;
      return fetch(BASE + url, { ...options, headers });
    }
    localStorage.clear();
    window.location.href = '/login/';
    return;
  }

  return response;
}

async function tryRefresh() {
  const refresh = localStorage.getItem('refresh_token');
  if (!refresh) return false;
  const res = await fetch('/api/auth/refresh/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh }),
  });
  if (!res.ok) return false;
  const data = await res.json();
  localStorage.setItem('access_token', data.access);
  return true;
}

// ─── Exported API functions ───────────────────────────────────────────────────

const API = {
  async login(username, password) {
    const res = await fetch('/api/auth/login/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    });
    return [res.ok, await res.json()];
  },

  async register(username, email, password) {
    const res = await fetch('/api/auth/register/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, email, password }),
    });
    return [res.ok, await res.json()];
  },

  async me() {
    const res = await apiFetch('/api/auth/me/');
    return res.ok ? res.json() : null;
  },

  async getTasks(params = {}) {
    const qs = new URLSearchParams(params).toString();
    const res = await apiFetch(`/api/tasks/${qs ? '?' + qs : ''}`);
    return res.ok ? res.json() : [];
  },

  async createTask(title, description) {
    const res = await apiFetch('/api/tasks/', {
      method: 'POST',
      body: JSON.stringify({ title, description }),
    });
    const data = await res.json();
    return [res.ok, data];
  },

  async updateTask(id, payload) {
    const res = await apiFetch(`/api/tasks/${id}/`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
    return [res.ok, await res.json()];
  },

  async deleteTask(id) {
    const res = await apiFetch(`/api/tasks/${id}/`, { method: 'DELETE' });
    return res.status === 204;
  },

  async regenerate(id) {
    const res = await apiFetch(`/api/tasks/${id}/regenerate/`, { method: 'POST' });
    return [res.ok, await res.json()];
  },

  async getStats() {
    const res = await apiFetch('/api/stats/');
    return res.ok ? res.json() : null;
  },
};
