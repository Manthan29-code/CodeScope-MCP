import { qs, qsa, prefersReducedMotion } from './utils.js';

// Framer Motion's framework-agnostic DOM API, loaded from CDN.
const MOTION_URL = 'https://cdn.jsdelivr.net/npm/framer-motion@12.23.24/dom/+esm';

let motionPromise = null;

export function loadMotion() {
  if (!motionPromise) {
    motionPromise = import(MOTION_URL).catch(() => null);
  }
  return motionPromise;
}

export async function initMotionEffects() {
  if (prefersReducedMotion()) return;

  const Motion = await loadMotion();
  if (!Motion) return;

  const { animate, inView, scroll } = Motion;

  const progressBar = qs('[data-scroll-progress]');
  if (progressBar && typeof scroll === 'function') {
    progressBar.style.opacity = '1';
    scroll(animate(progressBar, { scaleX: [0, 1] }, { ease: 'linear' }));
  }

  if (typeof inView === 'function' && typeof animate === 'function') {
    qsa('[data-motion-reveal]').forEach((element) => {
      // Elements already on screen stay static; only animate what scrolls in.
      if (element.getBoundingClientRect().top < window.innerHeight * 0.92) return;

      element.style.opacity = '0';
      const delay = Number.parseFloat(element.dataset.motionDelay || '0');

      inView(
        element,
        () => {
          animate(
            element,
            { opacity: [0, 1], transform: ['translateY(18px)', 'translateY(0px)'] },
            { duration: 0.65, delay, ease: [0.22, 1, 0.36, 1] }
          );
        },
        { amount: 0.15 }
      );
    });
  }
}

export async function animateTabIn(panel) {
  if (!panel || prefersReducedMotion()) return;

  const Motion = await loadMotion();
  if (!Motion || typeof Motion.animate !== 'function') return;

  const { animate } = Motion;
  const items = qsa('[data-motion-stagger]', panel);

  if (items.length) {
    items.forEach((item, index) => {
      animate(
        item,
        { opacity: [0, 1], transform: ['translateY(14px)', 'translateY(0px)'] },
        { duration: 0.5, delay: index * 0.04, ease: [0.22, 1, 0.36, 1] }
      );
    });
    return;
  }

  animate(
    panel,
    { opacity: [0, 1], transform: ['translateY(10px)', 'translateY(0px)'] },
    { duration: 0.4, ease: [0.22, 1, 0.36, 1] }
  );
}

export async function pulseElement(element) {
  if (!element || prefersReducedMotion()) return;

  const Motion = await loadMotion();
  if (!Motion || typeof Motion.animate !== 'function') return;

  Motion.animate(
    element,
    { transform: ['scale(1)', 'scale(0.94)', 'scale(1)'] },
    { duration: 0.28, ease: 'easeOut' }
  );
}
