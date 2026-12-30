import { pulseElement } from './motion.js';

async function copyText(text) {
  if (navigator.clipboard && window.isSecureContext) {
    try {
      await navigator.clipboard.writeText(text);
      return;
    } catch {
      // Fall through to the legacy path when clipboard permission is unavailable.
    }
  }

  const textarea = document.createElement('textarea');
  textarea.value = text;
  textarea.setAttribute('readonly', '');
  textarea.style.position = 'fixed';
  textarea.style.top = '-9999px';
  textarea.style.opacity = '0';
  document.body.appendChild(textarea);
  textarea.select();

  const copied = document.execCommand('copy');
  textarea.remove();

  if (!copied) throw new Error('Copy command was rejected');
}

export function initCopyButtons() {
  document.addEventListener('click', async (event) => {
    const button = event.target.closest('[data-copy]');
    if (!button) return;

    const container = button.closest('[data-code]') || button.closest('.code');
    const code = container ? container.querySelector('pre code') : null;
    if (!code) return;

    const text = code.textContent.replace(/\n$/, '');

    try {
      await copyText(text);
    } catch {
      return;
    }

    const label = button.querySelector('.copy-btn__label');

    if (button.dataset.resetTimer) {
      window.clearTimeout(Number(button.dataset.resetTimer));
    }

    button.classList.add('is-copied');
    if (label) label.textContent = 'Copied';
    pulseElement(button);

    const timer = window.setTimeout(() => {
      button.classList.remove('is-copied');
      if (label) label.textContent = 'Copy';
      delete button.dataset.resetTimer;
    }, 1800);

    button.dataset.resetTimer = String(timer);
  });
}
