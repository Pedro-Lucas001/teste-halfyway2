const CHAT_API_BASE = (import.meta.env.VITE_CHAT_API_URL || 'http://localhost:8001/api').replace(/\/$/, '');

export const chatBotApi = {
  async sendMessage({ sessionId, message, authToken }) {
    const response = await fetch(`${CHAT_API_BASE}/chat/message`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json',
      },
      body: JSON.stringify({
        session_id: sessionId,
        message,
        auth_token: authToken,
      }),
    });

    let payload = null;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }

    if (!response.ok) {
      throw new Error(
        payload?.detail ||
          payload?.message ||
          `Erro HTTP ${response.status} ao comunicar com o Microsserviço de I.A.`
      );
    }

    return payload;
  },

  async clearSession(sessionId) {
    const response = await fetch(`${CHAT_API_BASE}/chat/session/${encodeURIComponent(sessionId)}`, {
      method: 'DELETE',
    });
    return response.ok;
  },

  getReportDownloadUrl(filename) {
    return `${CHAT_API_BASE}/chat/reports/${encodeURIComponent(filename)}`;
  },
};
