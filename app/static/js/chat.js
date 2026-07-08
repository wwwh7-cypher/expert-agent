/**
 * Chat UI — message rendering, streaming display, tool call panels, auto-scroll.
 */

import Store from './store.js';
import API from './api.js';
import { renderMarkdown, setupCodeCopy } from './markdown.js';
import {
  $, $$, escapeHtml, formatTime, isNearBottom, scrollToBottom, createElement,
} from './utils.js';

let streamingEl = null;       // Current streaming message DOM element
let streamContentEl = null;   // Content div within streaming message
let abortController = null;   // For canceling active stream

/** Render all messages in the chat viewport */
export function renderMessages() {
  const container = $('#chatMessages');
  if (!container) return;

  const messages = Store.get('messages') || [];
  const isStreaming = Store.get('isStreaming');
  const viewport = $('#chatViewport');
  const wasNearBottom = viewport ? isNearBottom(viewport) : true;

  // Clear existing messages (keep welcome screen logic)
  const existingMessages = $$('.message-wrapper', container);
  existingMessages.forEach((el) => el.remove());

  // Also remove typing indicator and streaming elements
  const typingEl = $('#typingIndicator');
  const streamingMsgs = $$('.message-wrapper.streaming', container);
  streamingMsgs.forEach((el) => el.remove());

  messages.forEach((msg, index) => {
    const wrapper = buildMessageElement(msg, index);
    container.appendChild(wrapper);
  });

  // Show/hide welcome screen
  const welcome = $('#welcomeScreen');
  if (welcome) {
    welcome.style.display = messages.length === 0 && !isStreaming ? '' : 'none';
  }

  // Show typing indicator if streaming but no content yet
  if (typingEl) {
    const hasContent = Store.get('streamingContent');
    typingEl.classList.toggle('hidden', !(isStreaming && !hasContent));
  }

  // Auto-scroll
  if (viewport && wasNearBottom) {
    requestAnimationFrame(() => scrollToBottom(viewport, false));
  }
}

/** Build a single message DOM element */
function buildMessageElement(msg, index) {
  const wrapper = createElement('div', {
    className: `message-wrapper ${msg.role}`,
  });

  const bubble = createElement('div', { className: 'message-bubble' });
  const content = createElement('div', { className: 'message-content' });

  content.innerHTML = renderMarkdown(msg.content || '');

  // Render tool calls if present
  if (msg.tool_calls && msg.tool_calls.length > 0) {
    msg.tool_calls.forEach((tc) => {
      const panel = buildToolCallPanel(tc, true);
      // Insert tool panel before the last paragraph of content
      content.appendChild(panel);
    });
  }

  bubble.appendChild(content);

  // Timestamp
  if (msg.timestamp) {
    const time = createElement('div', { className: 'message-time' }, formatTime(msg.timestamp));
    wrapper.appendChild(bubble);
    wrapper.appendChild(time);
  } else {
    wrapper.appendChild(bubble);
  }

  return wrapper;
}

/** Build a tool call panel element */
function buildToolCallPanel(toolCall, initiallyDone = false) {
  const panel = createElement('div', {
    className: 'tool-call-panel' + (initiallyDone ? '' : ' expanded'),
  });

  const isDone = toolCall.status === 'done' || initiallyDone;
  const isError = toolCall.status === 'error';
  const statusClass = isDone ? 'check' : isError ? 'error-icon' : '';
  const statusContent = isDone
    ? '✓'
    : isError
      ? '✕'
      : '<span class="spinner"></span>';

  panel.innerHTML = `
    <div class="tool-call-header">
      <div class="tool-call-status">
        ${
          statusClass
            ? `<span class="${statusClass}">${statusContent}</span>`
            : statusContent
        }
      </div>
      <span class="tool-call-name">${escapeHtml(toolCall.tool_name || 'tool_call')}</span>
      <span class="tool-call-chevron">▾</span>
    </div>
    <div class="tool-call-body">
      <div class="tool-call-body-inner">
        ${
          toolCall.tool_input && Object.keys(toolCall.tool_input).length
            ? `<div class="tool-call-section-label">输入参数</div>
               <div class="tool-call-pre">${escapeHtml(JSON.stringify(toolCall.tool_input, null, 2))}</div>`
            : ''
        }
        ${
          toolCall.tool_output
            ? `<div class="tool-call-section-label">输出结果</div>
               <div class="tool-call-pre">${escapeHtml(toolCall.tool_output)}</div>`
            : toolCall.status === 'running'
              ? '<div class="tool-call-section-label">输出结果</div><div class="tool-call-pre">执行中...</div>'
              : ''
        }
      </div>
    </div>
  `;

  // Toggle expand/collapse
  const header = panel.querySelector('.tool-call-header');
  header.addEventListener('click', () => {
    panel.classList.toggle('expanded');
  });

  return panel;
}

/** Create or get the streaming message element */
export function ensureStreamingElement() {
  if (streamingEl && streamContentEl && streamingEl.parentNode) return;

  const container = $('#chatMessages');
  if (!container) return;

  // Remove any stale streaming elements
  const oldStreaming = container.querySelector('.message-wrapper.streaming');
  if (oldStreaming) oldStreaming.remove();

  streamingEl = createElement('div', {
    className: 'message-wrapper assistant streaming',
  });

  const bubble = createElement('div', { className: 'message-bubble' });
  streamContentEl = createElement('div', {
    className: 'message-content streaming-text streaming-cursor',
  });

  bubble.appendChild(streamContentEl);
  streamingEl.appendChild(bubble);
  container.appendChild(streamingEl);

  // Setup code copy on this element
  setupCodeCopy(streamingEl);

  const viewport = $('#chatViewport');
  if (viewport) scrollToBottom(viewport, true);
}

/** Update the streaming text content with markdown rendering */
export function updateStreamingContent(text) {
  ensureStreamingElement();
  if (!streamContentEl) return;

  // Hide typing indicator since we have content
  const typingEl = $('#typingIndicator');
  if (typingEl) typingEl.classList.add('hidden');

  streamContentEl.classList.add('streaming-cursor');
  streamContentEl.innerHTML = renderMarkdown(text);

  // Auto-scroll
  const viewport = $('#chatViewport');
  if (viewport && isNearBottom(viewport, 120)) {
    requestAnimationFrame(() => scrollToBottom(viewport, false));
  }
}

/** Finalize the streaming message (remove cursor, mark done) */
export function finalizeStreaming() {
  if (streamContentEl) {
    streamContentEl.classList.remove('streaming-cursor');
  }
  streamingEl = null;
  streamContentEl = null;
}

/** Add a tool call panel to the streaming message */
export function addStreamingToolCall(toolCall) {
  ensureStreamingElement();
  if (!streamingEl) return;

  const panel = buildToolCallPanel(toolCall, false);
  const bubble = streamingEl.querySelector('.message-bubble');
  if (bubble) {
    bubble.appendChild(panel);
  }
}

/** Update an existing tool call panel in the streaming message */
export function updateStreamingToolCall(callId, updates) {
  if (!streamingEl) return;

  const panels = streamingEl.querySelectorAll('.tool-call-panel');
  for (const panel of panels) {
    const nameSpan = panel.querySelector('.tool-call-name');
    if (!nameSpan) continue;

    // Find by matching call_id in the header (heuristic)
    const bodyInner = panel.querySelector('.tool-call-body-inner');
    const outputPre = panel.querySelector('.tool-call-pre:last-child');

    if (updates.status === 'done') {
      const statusDiv = panel.querySelector('.tool-call-status');
      if (statusDiv) {
        statusDiv.innerHTML = '<span class="check">✓</span>';
      }
      panel.classList.remove('expanded');
      if (outputPre) {
        outputPre.textContent = updates.tool_output || '';
      }
    }

    if (updates.content && outputPre) {
      outputPre.textContent = updates.content;
    }
  }
}

/** Send a message and start streaming */
export async function sendMessage(message) {
  const sessionId = Store.get('currentSessionId');
  if (!sessionId || Store.get('isStreaming')) return;

  const trimmed = message.trim();
  if (!trimmed) return;

  Store.set('isStreaming', true);
  Store.set('streamingContent', '');
  Store.set('error', null);
  Store.set('activeToolCalls', {});

  // Add user message to local state immediately for optimistic UI
  const userMsg = {
    role: 'user',
    content: trimmed,
    timestamp: new Date().toISOString(),
    tool_calls: null,
  };
  const currentMessages = Store.get('messages') || [];
  Store.set('messages', [...currentMessages, userMsg]);

  // Clear input
  const inputEl = $('#messageInput');
  if (inputEl) {
    inputEl.value = '';
    resizeInput();
  }

  // Focus input
  if (inputEl) inputEl.focus();

  // Update welcome screen visibility
  const welcome = $('#welcomeScreen');
  if (welcome) welcome.style.display = 'none';

  let fullContent = '';
  const toolCallRegistry = {};

  abortController = API.streamChat(sessionId, trimmed, (event) => {
    switch (event.type) {
      case 'thinking_start':
        // Show typing indicator handled by renderMessages
        break;

      case 'thinking_end':
        break;

      case 'text_start':
        break;

      case 'text':
        fullContent += event.content;
        Store.set('streamingContent', fullContent);
        break;

      case 'text_end':
        break;

      case 'tool_call_start':
        toolCallRegistry[event.call_id] = {
          call_id: event.call_id,
          tool_name: event.tool_name,
          tool_input: event.tool_input,
          status: 'running',
          tool_output: '',
        };
        Store.set('activeToolCalls', { ...toolCallRegistry });
        addStreamingToolCall(toolCallRegistry[event.call_id]);
        break;

      case 'tool_call_progress':
        if (toolCallRegistry[event.call_id]) {
          toolCallRegistry[event.call_id].status = 'running';
        }
        break;

      case 'tool_call_end':
        if (toolCallRegistry[event.call_id]) {
          toolCallRegistry[event.call_id].status = 'done';
          toolCallRegistry[event.call_id].tool_output = event.tool_output;
          Store.set('activeToolCalls', { ...toolCallRegistry });
        }
        break;

      case 'done':
        fullContent = event.full_content || fullContent;
        finalizeStreaming();

        // Add assistant message to local state
        const assistantMsg = {
          role: 'assistant',
          content: fullContent,
          timestamp: event.completed_at || new Date().toISOString(),
          tool_calls: event.tool_calls || null,
        };
        const msgs = Store.get('messages') || [];
        Store.set('messages', [...msgs, assistantMsg]);

        Store.set('isStreaming', false);
        Store.set('streamingContent', '');
        Store.set('activeToolCalls', {});
        abortController = null;
        break;

      case 'error':
        Store.set('error', event.content);
        finalizeStreaming();
        Store.set('isStreaming', false);
        abortController = null;
        break;
    }
  });
}

/** Cancel the current streaming response */
export function cancelStream() {
  if (abortController) {
    abortController.abort();
    abortController = null;
  }
  finalizeStreaming();
  Store.resetStream();
}

/** Resize the textarea input based on content */
export function resizeInput() {
  const inputEl = $('#messageInput');
  if (!inputEl) return;

  inputEl.style.height = 'auto';
  const newHeight = Math.min(inputEl.scrollHeight, 200); // 200px max
  inputEl.style.height = newHeight + 'px';
  inputEl.style.overflowY = inputEl.scrollHeight > 200 ? 'auto' : 'hidden';
}

/** Update the send button state */
export function updateSendButton() {
  const inputEl = $('#messageInput');
  const sendBtn = $('#btnSend');
  if (!inputEl || !sendBtn) return;

  const hasContent = inputEl.value.trim().length > 0;
  const isStreaming = Store.get('isStreaming');

  sendBtn.disabled = !hasContent || isStreaming;
  sendBtn.classList.toggle('has-content', hasContent && !isStreaming);
}

/** Setup input area event handlers */
export function setupInputEvents() {
  const inputEl = $('#messageInput');
  const sendBtn = $('#btnSend');

  if (!inputEl) return;

  // Input changes
  inputEl.addEventListener('input', () => {
    resizeInput();
    updateSendButton();
  });

  // Keypress handler
  inputEl.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (!Store.get('isStreaming') && inputEl.value.trim()) {
        sendMessage(inputEl.value);
      }
    }
  });

  // Send button click
  if (sendBtn) {
    sendBtn.addEventListener('click', () => {
      if (!Store.get('isStreaming') && inputEl.value.trim()) {
        sendMessage(inputEl.value);
      }
    });
  }

  // Suggestion chips
  const chips = $$('.chip');
  chips.forEach((chip) => {
    chip.addEventListener('click', () => {
      const text = chip.textContent.trim();
      if (text && !Store.get('isStreaming')) {
        inputEl.value = text;
        resizeInput();
        updateSendButton();
        sendMessage(text);
      }
    });
  });
}

/** Initialize chat — setup subscriptions and code copy delegation */
export function initChat() {
  const container = $('#chatMessages');
  if (container) {
    setupCodeCopy(container);
  }

  // Subscribe to state changes
  Store.on('messages', () => renderMessages());
  Store.on('streamingContent', (content) => {
    if (content) updateStreamingContent(content);
  });
  Store.on('isStreaming', () => {
    updateSendButton();
    renderMessages();
  });
  Store.on('error', (err) => {
    if (err) {
      updateSendButton();
      renderMessages();
    }
  });
  Store.on('currentSessionId', () => {
    renderMessages();
    const inputEl = $('#messageInput');
    if (inputEl) {
      inputEl.value = '';
      resizeInput();
      updateSendButton();
      inputEl.focus();
    }
  });
}
