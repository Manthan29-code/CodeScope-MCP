import { qs, qsa, prefersReducedMotion } from './utils.js';

export function initDiscovery() {
  const root = qs('[data-discovery]');
  if (!root) return;

  const tabs = qsa('.phase-tab', root);
  const panels = qsa('[data-phase-panel]', root);
  const title = qs('[data-phase-title]', root);
  const fill = qs('[data-phase-fill]', root);

  if (!tabs.length || !panels.length) return;

  const animatePanel = (panel) => {
    if (prefersReducedMotion()) return;

    const gsap = window.gsap;
    if (!gsap) return;

    const parts = qsa('.terminal__call, .terminal__out, .terminal__note', panel);
    if (!parts.length) return;

    gsap.fromTo(
      parts,
      { opacity: 0, y: 8 },
      { opacity: 1, y: 0, duration: 0.36, stagger: 0.06, ease: 'power2.out', overwrite: true }
    );
  };

  const setActive = (index, { focus = false, animate = true } = {}) => {
    const tab = tabs[index];
    const panel = panels[index];
    if (!tab || !panel) return;

    tabs.forEach((item, itemIndex) => {
      const active = itemIndex === index;
      item.setAttribute('aria-selected', String(active));
      item.setAttribute('tabindex', active ? '0' : '-1');
      item.classList.toggle('is-active', active);
    });

    panels.forEach((item, itemIndex) => {
      const active = itemIndex === index;
      item.classList.toggle('is-active', active);
      item.hidden = !active;
    });

    if (title) title.textContent = panel.dataset.phaseTitle || '';
    if (fill) fill.style.width = `${((index + 1) / tabs.length) * 100}%`;
    if (focus) tab.focus();
    if (animate) animatePanel(panel);
  };

  setActive(0, { animate: false });

  tabs.forEach((tab, index) => {
    tab.addEventListener('click', () => {
      if (tab.getAttribute('aria-selected') === 'true') return;
      setActive(index);
    });

    tab.addEventListener('keydown', (event) => {
      let nextIndex = null;

      if (event.key === 'ArrowRight') nextIndex = (index + 1) % tabs.length;
      else if (event.key === 'ArrowLeft') nextIndex = (index - 1 + tabs.length) % tabs.length;
      else if (event.key === 'Home') nextIndex = 0;
      else if (event.key === 'End') nextIndex = tabs.length - 1;

      if (nextIndex === null) return;

      event.preventDefault();
      setActive(nextIndex, { focus: true });
    });
  });
}
