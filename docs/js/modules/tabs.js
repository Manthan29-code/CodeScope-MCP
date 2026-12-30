import { qsa } from './utils.js';
import { animateTabIn } from './motion.js';

export function initTabs() {
  qsa('[data-tabs]').forEach((root) => {
    const tabs = qsa('[role="tab"]', root);
    if (!tabs.length) return;

    const panelFor = (tab) => {
      const id = tab.getAttribute('aria-controls');
      return id ? document.getElementById(id) : null;
    };

    const panels = tabs.map(panelFor).filter(Boolean);

    const activate = (nextTab, { focus = false, animate = true } = {}) => {
      tabs.forEach((tab) => {
        const selected = tab === nextTab;
        tab.setAttribute('aria-selected', String(selected));
        tab.setAttribute('tabindex', selected ? '0' : '-1');
        tab.classList.toggle('is-active', selected);

        const panel = panelFor(tab);
        if (panel) {
          panel.classList.toggle('is-active', selected);
          panel.hidden = !selected;
        }
      });

      if (focus) nextTab.focus();

      const activePanel = panelFor(nextTab);
      if (activePanel && animate) animateTabIn(activePanel);

      if (window.ScrollTrigger && typeof window.ScrollTrigger.refresh === 'function') {
        window.setTimeout(() => window.ScrollTrigger.refresh(), 60);
      }
    };

    const initialTab = tabs.find((tab) => tab.getAttribute('aria-selected') === 'true') || tabs[0];
    const initialPanel = panelFor(initialTab);

    panels.forEach((panel) => {
      const active = panel === initialPanel;
      panel.classList.toggle('is-active', active);
      panel.hidden = !active;
    });

    tabs.forEach((tab) => {
      tab.addEventListener('click', () => {
        if (tab.getAttribute('aria-selected') === 'true') return;
        activate(tab);
      });

      tab.addEventListener('keydown', (event) => {
        const currentIndex = tabs.indexOf(tab);
        let nextIndex = null;

        if (event.key === 'ArrowRight') nextIndex = (currentIndex + 1) % tabs.length;
        else if (event.key === 'ArrowLeft') nextIndex = (currentIndex - 1 + tabs.length) % tabs.length;
        else if (event.key === 'Home') nextIndex = 0;
        else if (event.key === 'End') nextIndex = tabs.length - 1;

        if (nextIndex === null) return;

        event.preventDefault();
        activate(tabs[nextIndex], { focus: true });
      });
    });
  });
}
