/**
 * Session sidebar — list rendering, create/delete/switch sessions.
 */

import Store from './store.js';
import API from './api.js';
import { cancelStream } from './chat.js';
import { $, formatDate, escapeHtml } from './utils.js';

/** Fetch sessions from backend and update store */
export async function loadSessions() {
  try {
    Store.set('loading', true);
    const sessions = await API.listSessions();
    Store.set('sessions', sessions);
  } catch (err) {
    console.error('Failed to load sessions:', err);
    Store.set('error', 'Failed to load sessions');
  } finally {
    Store.set('loading', false);
  }
}

/** Render the session list in the sidebar */
export function renderSessionList() {
  const container = $('#sessionList');
  if (!container) return;

  const sessions = Store.get('sessions') || [];
  const currentId = Store.get('currentSessionId');

  if (sessions.length === 0) {
    container.innerHTML = `
      <div class="session-list-empty">
        暂无对话记录。<br>点击"新建对话"开始提问。
      </div>`;
    return;
  }

  container.innerHTML = sessions
    .map((s) => {
      const isActive = s.id === currentId;
      return `
      <div class="session-item${isActive ? ' active' : ''}" data-session-id="${escapeHtml(s.id)}">
        <div class="session-item-content">
          <div class="session-item-title">${escapeHtml(s.title)}</div>
          <div class="session-item-meta">
            ${formatDate(s.created_at)} · ${s.message_count || 0} 条消息
          </div>
        </div>
        <button class="session-item-delete" data-delete-id="${escapeHtml(s.id)}" title="删除对话">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polyline points="3 6 5 6 21 6"/>
            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
          </svg>
        </button>
      </div>`;
    })
    .join('');
}

/** Handle sidebar events (click, delete) */
export function setupSidebarEvents() {
  const sidebar = $('#sidebar');
  if (!sidebar) return;

  sidebar.addEventListener('click', async (e) => {
    // Session item click (switch session)
    const item = e.target.closest('.session-item');
    if (item && !e.target.closest('.session-item-delete')) {
      const sessionId = item.dataset.sessionId;
      if (sessionId && sessionId !== Store.get('currentSessionId')) {
        await switchSession(sessionId);
      }
      return;
    }

    // Delete button click
    const deleteBtn = e.target.closest('.session-item-delete');
    if (deleteBtn) {
      e.stopPropagation();
      const sessionId = deleteBtn.dataset.deleteId;
      if (sessionId) {
        await deleteSession(sessionId);
      }
      return;
    }

    // New chat button
    if (e.target.closest('#btnNewChat')) {
      await createNewSession();
    }
  });
}

/** Create a new session and switch to it */
export async function createNewSession() {
  try {
    const session = await API.createSession();
    await loadSessions();
    await switchSession(session.id);
  } catch (err) {
    console.error('Failed to create session:', err);
    Store.set('error', 'Failed to create new session');
  }
}

/** Switch to a different session */
async function switchSession(sessionId) {
  try {
    const session = await API.getSession(sessionId);
    cancelStream();
    Store.set('currentSessionId', sessionId);
    Store.set('messages', session.messages || []);
    Store.resetStream();
  } catch (err) {
    console.error('Failed to load session:', err);
    Store.set('error', 'Failed to load conversation');
  }
}

/** Delete a session */
async function deleteSession(sessionId) {
  try {
    await API.deleteSession(sessionId);

    if (Store.get('currentSessionId') === sessionId) {
      cancelStream();
      Store.set('currentSessionId', null);
      Store.set('messages', []);
      Store.resetStream();
    }

    await loadSessions();

    // If no current session, auto-create one or switch to first
    if (!Store.get('currentSessionId')) {
      const sessions = Store.get('sessions');
      if (sessions.length > 0) {
        await switchSession(sessions[0].id);
      } else {
        await createNewSession();
      }
    }
  } catch (err) {
    console.error('Failed to delete session:', err);
    Store.set('error', 'Failed to delete session');
  }
}
