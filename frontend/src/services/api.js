const PHP_API_BASE = (import.meta.env.VITE_PHP_API_URL || 'http://localhost:8000/api').replace(/\/$/, '');

export function getStoredToken() {
  return localStorage.getItem('nexusops_token') || '';
}

async function request(path, options = {}) {
  const token = getStoredToken();
  const headers = {
    'Content-Type': 'application/json',
    Accept: 'application/json',
    ...(options.headers || {}),
  };

  if (token && !options.skipAuth) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${PHP_API_BASE}${path}`, {
    ...options,
    headers,
  });

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok) {
    const error = new Error(payload?.message || `Erro HTTP ${response.status} ao comunicar com o Back-End PHP.`);
    error.status = response.status;
    error.details = payload?.details || null;
    throw error;
  }

  return payload;
}

export const authApi = {
  login: (email, password) =>
    request('/auth/login', {
      method: 'POST',
      skipAuth: true,
      body: JSON.stringify({ email, password }),
    }),
  me: () => request('/auth/me'),
};

export const itensApi = {
  list: (params = {}) => {
    const query = new URLSearchParams();
    if (params.search) query.set('search', params.search);
    if (params.categoria && params.categoria !== 'TODAS') query.set('categoria', params.categoria);
    const qs = query.toString();
    return request(`/itens${qs ? `?${qs}` : ''}`);
  },
  create: (data) =>
    request('/itens', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  update: (id, data) =>
    request(`/itens/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  remove: (id) =>
    request(`/itens/${id}`, {
      method: 'DELETE',
    }),
};

export const servicosApi = {
  list: (params = {}) => {
    const query = new URLSearchParams();
    if (params.search) query.set('search', params.search);
    if (params.status && params.status !== 'TODOS') query.set('status', params.status);
    const qs = query.toString();
    return request(`/servicos${qs ? `?${qs}` : ''}`);
  },
  create: (data) =>
    request('/servicos', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  update: (id, data) =>
    request(`/servicos/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  remove: (id) =>
    request(`/servicos/${id}`, {
      method: 'DELETE',
    }),
};

export const chatLogsApi = {
  list: (limit = 15) => request(`/chat-logs?limit=${limit}`),
};
