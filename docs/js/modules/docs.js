import { qs, qsa } from './utils.js';

export function initDocsToc() {
  const docsSections = qsa('.docs');
  if (!docsSections.length) return;

  const header = qs('[data-header]');
  let scheduled = false;

  const update = () => {
    scheduled = false;
    const headerHeight = header ? header.getBoundingClientRect().height : 0;
    const offset = headerHeight + 120;

    docsSections.forEach((docs) => {
      const toc = qs('[data-toc]', docs);
      if (!toc) return;

      const links = qsa('a[href^="#"]', toc);
      const items = links
        .map((link) => {
          const target = document.getElementById(link.getAttribute('href').slice(1));
          return target ? { link, target } : null;
        })
        .filter(Boolean);

      if (!items.length) return;

      let active = items[0];
      items.forEach((item) => {
        if (item.target.getBoundingClientRect().top <= offset) active = item;
      });

      links.forEach((link) => {
        const isActive = link === active.link;
        link.classList.toggle('is-active', isActive);
        if (isActive) link.setAttribute('aria-current', 'location');
        else link.removeAttribute('aria-current');
      });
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
