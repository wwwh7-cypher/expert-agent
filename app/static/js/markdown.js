/**
 * Markdown rendering — marked.js + highlight.js integration.
 * Configures marked with GFM, syntax highlighting, and safe HTML output.
 */

import { escapeHtml, copyToClipboard } from './utils.js';

// marked and hljs are loaded globally from CDN scripts in index.html
const marked = window.marked;
const hljs = window.hljs;

/**
 * Initialize marked.js with custom renderer and highlighting.
 * Must be called after DOM is ready.
 */
export function initMarkdown() {
  if (!marked) {
    console.warn('marked.js not loaded — markdown rendering disabled');
    return;
  }

  // Custom renderer for code blocks with copy button
  const renderer = new marked.Renderer();

  renderer.code = function ({ text, lang }) {
    let highlighted;
    let detectedLang = lang || '';

    if (hljs) {
      if (lang && hljs.getLanguage(lang)) {
        highlighted = hljs.highlight(text, { language: lang }).value;
      } else {
        const result = hljs.highlightAuto(text);
        highlighted = result.value;
        if (!lang) detectedLang = result.language || '';
      }
    } else {
      highlighted = escapeHtml(text);
    }

    const langDisplay = detectedLang || 'code';
    const codeId = 'code-' + Math.random().toString(36).slice(2, 9);

    return `
<div class="code-block-wrapper">
  <div class="code-block-header">
    <span class="code-language">${escapeHtml(langDisplay)}</span>
    <button class="code-copy-btn" data-code-id="${codeId}" title="复制代码">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <rect x="9" y="9" width="13" height="13" rx="2" ry="2"/>
        <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>
      </svg>
      <span>复制</span>
    </button>
  </div>
  <pre><code id="${codeId}" class="hljs${detectedLang ? ' language-' + detectedLang : ''}">${highlighted}</code></pre>
</div>`;
  };

  // Add target="_blank" to links
  renderer.link = function ({ href, title, text }) {
    const titleAttr = title ? ` title="${escapeHtml(title)}"` : '';
    return `<a href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer"${titleAttr}>${text}</a>`;
  };

  // Custom image renderer (don't open in new tab)
  renderer.image = function ({ href, title, text }) {
    const titleAttr = title ? ` title="${escapeHtml(title)}"` : '';
    return `<img src="${escapeHtml(href)}" alt="${escapeHtml(text)}"${titleAttr} loading="lazy" />`;
  };

  marked.setOptions({
    renderer,
    gfm: true,
    breaks: true,
    pedantic: false,
  });
}

/**
 * Render markdown text to HTML.
 */
export function renderMarkdown(text) {
  if (!marked) {
    return `<p>${escapeHtml(text)}</p>`;
  }
  try {
    return marked.parse(text);
  } catch (e) {
    console.error('Markdown parse error:', e);
    return `<p>${escapeHtml(text)}</p>`;
  }
}

/**
 * Set up code copy button event delegation on the chat container.
 */
export function setupCodeCopy(container) {
  container.addEventListener('click', async (e) => {
    const btn = e.target.closest('.code-copy-btn');
    if (!btn) return;

    const codeId = btn.dataset.codeId;
    const codeEl = document.getElementById(codeId);
    if (!codeEl) return;

    const text = codeEl.textContent;
    const success = await copyToClipboard(text);

    if (success) {
      const label = btn.querySelector('span');
      const origText = label.textContent;
      label.textContent = '已复制！';
      btn.classList.add('copied');

      setTimeout(() => {
        label.textContent = origText;
        btn.classList.remove('copied');
      }, 2000);
    }
  });
}

export { marked, hljs };
