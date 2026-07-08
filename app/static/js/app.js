/**
 * App entry point — bootstraps all modules on DOMContentLoaded.
 */

import Store from './store.js';
import { initMarkdown } from './markdown.js';
import { initChat, setupInputEvents, renderMessages, updateSendButton, resizeInput } from './chat.js';
import {
  loadSessions,
  createNewSession,
  renderSessionList,
  setupSidebarEvents,
} from './sessions.js';
import { $ } from './utils.js';

/**
 * Initialize the application.
 */
async function boot() {
  // 1. Initialize markdown renderer
  initMarkdown();

  // 2. Initialize chat UI (sets up storage subscriptions)
  initChat();

  // 3. Setup input handlers
  setupInputEvents();

  // 4. Setup sidebar events
  setupSidebarEvents();

  // 5. Subscribe sidebar to state changes
  Store.on('sessions', () => renderSessionList());
  Store.on('currentSessionId', () => renderSessionList());

  // 6. Load sessions from backend
  await loadSessions();

  // 7. If there's a session, switch to the most recent one
  const sessions = Store.get('sessions') || [];
  if (sessions.length > 0) {
    const { getSession } = await import('./api.js');
    try {
      const session = await getSession(sessions[0].id);
      Store.set('currentSessionId', sessions[0].id);
      Store.set('messages', session.messages || []);
    } catch (err) {
      console.error('Failed to load initial session:', err);
      Store.set('currentSessionId', sessions[0].id);
    }
  }

  // 8. Initialize input state
  updateSendButton();
  resizeInput();

  // 9. Reveal the app (prevent FOUC)
  const app = $('#app');
  if (app) {
    app.classList.add('ready');
  }

  // 10. Focus input
  const inputEl = $('#messageInput');
  if (inputEl) inputEl.focus();

  console.log('Expert Knowledge Agent ready');
}

// Boot on DOM ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', boot);
} else {
  boot();
}
