import { qs, qsa, prefersReducedMotion } from './utils.js';
import { loadMotion } from './motion.js';

export function initNavigation() {
  initHeaderState();
  initMobileMenu();
  initScrollSpy();
}

function initHeaderState() {
  const header = qs('[data-header]');
  if (!header) return;

  let scheduled = false;

  const update = () => {
    scheduled = false;
    header.classList.toggle('is-scrolled', window.scrollY > 12);
  };

  window.addEventListener(
    'scroll',
    () => {
      if (scheduled) return;
      scheduled = true;
      requestAnimationFrame(update);
    },
    { passive: true }
  );

  update();
}

function initMobileMenu() {
  const toggle = qs('[data-nav-toggle]');
  const panel = qs('[data-mobile-nav]');
  if (!toggle || !panel) return;

  const main = qs('#main');
  const footer = qs('.site-footer');
  let open = false;
  let closeTimer = 0;

  const setBackgroundInert = (inert) => {
    if (main) main.toggleAttribute('inert', inert);
    if (footer) footer.toggleAttribute('inert', inert);
  };

  const openMenu = async () => {
    window.clearTimeout(closeTimer);
    open = true;
    toggle.setAttribute('aria-expanded', 'true');
    toggle.setAttribute('aria-label', 'Close menu');
    document.body.classList.add('nav-open');
    setBackgroundInert(true);
    panel.hidden = false;

    if (prefersReducedMotion()) return;

    const Motion = await loadMotion();
    if (!Motion || !open) return;

    Motion.animate(
      panel,
      { opacity: [0, 1], transform: ['translateY(-10px)', 'translateY(0px)'] },
      { duration: 0.28, ease: [0.22, 1, 0.36, 1] }
    );

    qsa('.mobile-nav__links a', panel).forEach((link, index) => {
      Motion.animate(
        link,
        { opacity: [0, 1], transform: ['translateY(10px)', 'translateY(0px)'] },
        { duration: 0.35, delay: 0.04 + index * 0.035, ease: [0.22, 1, 0.36, 1] }
      );
    });
  };

  const closeMenu = (restoreFocus = false) => {
    if (!open) return;

    open = false;
    toggle.setAttribute('aria-expanded', 'false');
    toggle.setAttribute('aria-label', 'Open menu');
    document.body.classList.remove('nav-open');
    setBackgroundInert(false);
    if (restoreFocus) toggle.focus();

    window.clearTimeout(closeTimer);

    const hide = () => {
      if (!open) panel.hidden = true;
    };

    if (prefersReducedMotion()) {
      hide();
      return;
    }

    loadMotion().then((Motion) => {
      if (open) return;
      if (!Motion) {
        hide();
        return;
      }

      Motion.animate(
        panel,
        { opacity: [1, 0], transform: ['translateY(0px)', 'translateY(-8px)'] },
        { duration: 0.2, ease: 'easeIn' }
      );
      closeTimer = window.setTimeout(hide, 210);
    });
  };

  toggle.addEventListener('click', () => {
    if (open) closeMenu(true);
    else openMenu();
  });

  qsa('a', panel).forEach((link) => {
    link.addEventListener('click', () => closeMenu(false));
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && open) closeMenu(true);
  });

  window.addEventListener('resize', () => {
    if (window.innerWidth > 1020 && open) closeMenu(false);
  });
}

function initScrollSpy() {
  const header = qs('[data-header]');
  const links = qsa('[data-nav-link]');
  if (!links.length) return;

  const items = links
    .map((link) => {
      const href = link.getAttribute('href') || '';
      const section = href.startsWith('#') ? document.getElementById(href.slice(1)) : null;
      return section ? { link, section } : null;
    })
    .filter(Boolean);

  if (!items.length) return;

  let scheduled = false;

  const update = () => {
    scheduled = false;
    const headerHeight = header ? header.getBoundingClientRect().height : 0;
    const offset = headerHeight + Math.min(window.innerHeight * 0.32, 260);
    let current = null;

    items.forEach((item) => {
      if (item.section.getBoundingClientRect().top <= offset) current = item;
    });

    if (current && current.section.getBoundingClientRect().bottom < offset) current = null;

    items.forEach(({ link }) => {
      const active = Boolean(current && link === current.link);
      link.classList.toggle('is-active', active);
      if (active) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
  };

  const onScroll = () => {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(update);
  };

  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll);
  update();
}
