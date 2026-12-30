import { qsa } from './utils.js';

export function initBranding() {
  qsa('img[data-logo]').forEach((image) => {
    const markMissing = () => image.classList.add('is-missing');
    const markLoaded = () => image.classList.remove('is-missing');

    image.addEventListener('error', markMissing);
    image.addEventListener('load', markLoaded);

    if (image.complete) {
      if (image.naturalWidth === 0) markMissing();
      else markLoaded();
    }
  });
}
