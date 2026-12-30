import { qs, qsa, prefersReducedMotion } from './utils.js';

export function initGsapAnimations() {
  const gsap = window.gsap;
  const ScrollTrigger = window.ScrollTrigger;

  if (!gsap || !ScrollTrigger) return;

  gsap.registerPlugin(ScrollTrigger);

  if (!prefersReducedMotion()) {
    initHeroIntro(gsap);
    initScrollReveals(gsap);
    initFooterReticle(gsap);
  }

  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(() => ScrollTrigger.refresh());
  }

  window.addEventListener('load', () => ScrollTrigger.refresh(), { once: true });
}

function initHeroIntro(gsap) {
  const hero = qs('.hero');
  if (!hero) return;

  const timeline = gsap.timeline({ defaults: { ease: 'power3.out' }, delay: 0.05 });

  timeline
    .from(
      '.hero [data-hero-item]',
      { y: 22, opacity: 0, duration: 0.8, stagger: 0.08 },
      0.1
    )
    .from(
      '.hero [data-hero-line]',
      { yPercent: 118, duration: 1.05, stagger: 0.1, ease: 'expo.out' },
      0.12
    )
    .from(
      '[data-hero-stage]',
      { opacity: 0, scale: 0.94, y: 24, duration: 1.2, ease: 'expo.out' },
      0.28
    )
    .from(
      '.command-rail li',
      { opacity: 0, y: 14, duration: 0.6, stagger: 0.07 },
      0.62
    )
    .from(
      '.hero-flow__tag, .hero-flow__status',
      { opacity: 0, duration: 0.45, stagger: 0.05 },
      0.88
    );

  const media = gsap.matchMedia();
  media.add('(min-width: 1021px)', () => {
    gsap.to('.hero-flow', {
      yPercent: 6,
      ease: 'none',
      scrollTrigger: {
        trigger: '.hero',
        start: 'top top',
        end: 'bottom top',
        scrub: true,
      },
    });

    gsap.to('.hero__copy', {
      yPercent: -4,
      ease: 'none',
      scrollTrigger: {
        trigger: '.hero',
        start: 'top top',
        end: 'bottom top',
        scrub: true,
      },
    });
  });
}

function initScrollReveals(gsap) {
  qsa('[data-reveal]').forEach((element) => {
    if (element.closest('.hero')) return;

    const type = element.dataset.reveal || 'up';

    if (type === 'stagger') {
      const children = Array.from(element.children);
      if (!children.length) return;

      gsap.from(children, {
        opacity: 0,
        y: 24,
        duration: 0.72,
        stagger: 0.075,
        ease: 'power3.out',
        scrollTrigger: {
          trigger: element,
          start: 'top 84%',
          once: true,
        },
      });
      return;
    }

    const from = {
      opacity: 0,
      duration: 0.85,
      ease: 'power3.out',
      scrollTrigger: {
        trigger: element,
        start: 'top 86%',
        once: true,
      },
    };

    if (type === 'scale') {
      from.scale = 0.97;
      from.y = 18;
      from.transformOrigin = 'center top';
    } else if (type === 'line') {
      from.scaleX = 0;
      from.transformOrigin = 'left center';
    } else if (type === 'left') {
      from.x = -24;
    } else {
      from.y = 26;
    }

    gsap.from(element, from);
  });

  const chatItems = qsa('[data-chat-item]');
  if (chatItems.length) {
    gsap.from(chatItems, {
      opacity: 0,
      y: 14,
      duration: 0.55,
      stagger: 0.07,
      ease: 'power2.out',
      scrollTrigger: {
        trigger: '.demo-stage',
        start: 'top 78%',
        once: true,
      },
    });
  }
}

function initFooterReticle(gsap) {
  const reticle = qs('[data-reticle]');
  if (!reticle) return;

  gsap.fromTo(
    reticle,
    { rotate: -25 },
    {
      rotate: 40,
      ease: 'none',
      transformOrigin: '50% 50%',
      scrollTrigger: {
        trigger: '.site-footer',
        start: 'top bottom',
        end: 'bottom bottom',
        scrub: true,
      },
    }
  );
}
