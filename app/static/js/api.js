/**
 * API client — fetch wrappers for all backend endpoints.
 */

const API = {
  /** Fetch all sessions */
  async listSessions() {
    const res = await fetch('/api/sessions');
    if (!res.ok) throw new Error('Failed to fetch sessions');
    const data = await res.json();
    return data.sessions;
  },

  /** Create a new session */
  async createSession(title = '新对话') {
    const res = await fetch('/api/sessions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title }),
    });
    if (!res.ok) throw new Error('Failed to create session');
    return await res.json();
  },

  /** Get a single session with messages */
  async getSession(sessionId) {
    const res = await fetch(`/api/sessions/${sessionId}`);
    if (!res.ok) throw new Error('Session not found');
    return await res.json();
  },

  /** Delete a session */
  async deleteSession(sessionId) {
    const res = await fetch(`/api/sessions/${sessionId}`, { method: 'DELETE' });
    if (!res.ok) throw new Error('Failed to delete session');
    return await res.json();
  },

  /**
   * Stream a chat response via SSE using fetch + ReadableStream.
   * Calls eventCallback(event) for each SSE event received.
   * Returns an AbortController for cancellation.
   */
  streamChat(sessionId, message, eventCallback) {
    const controller = new AbortController();

    (async () => {
      try {
        const res = await fetch('/api/chat/stream', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ session_id: sessionId, message }),
          signal: controller.signal,
        });

        if (!res.ok) {
          const errText = await res.text();
          try {
            const errJson = JSON.parse(errText.replace(/^data: /, ''));
            eventCallback({
              type: 'error',
              content: errJson.content || errJson.error || 'Request failed',
            });
          } catch {
            eventCallback({ type: 'error', content: `HTTP ${res.status}: Request failed` });
          }
          return;
        }

        const reader = res.body.getReader();
        const decoder = new TextDecoder('utf-8');
        let buffer = '';

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });

          // Parse complete SSE frames
          const frames = buffer.split('\n\n');
          buffer = frames.pop() || '';

          for (const frame of frames) {
            const lines = frame.split('\n');
            for (const line of lines) {
              const trimmed = line.trim();
              if (!trimmed || !trimmed.startsWith('data: ')) continue;

              const jsonStr = trimmed.slice(6); // Remove "data: " prefix
              if (!jsonStr) continue;

              try {
                const event = JSON.parse(jsonStr);
                eventCallback(event);
              } catch (e) {
                console.warn('Failed to parse SSE frame:', jsonStr);
              }
            }
          }
        }

        // Process any remaining data in buffer
        if (buffer.trim()) {
          const lines = buffer.split('\n');
          for (const line of lines) {
            const trimmed = line.trim();
            if (!trimmed || !trimmed.startsWith('data: ')) continue;
            try {
              const event = JSON.parse(trimmed.slice(6));
              eventCallback(event);
            } catch (e) {
              console.warn('Failed to parse trailing SSE frame');
            }
          }
        }
      } catch (err) {
        if (err.name === 'AbortError') return;
        eventCallback({ type: 'error', content: err.message || 'Connection lost' });
      }
    })();

    return controller;
  },
};

export default API;
