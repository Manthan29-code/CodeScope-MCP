import { qs } from './utils.js';

// Add any of these filenames to the assets folder; the first one found replaces the chat fallback.
const VIDEO_CANDIDATES = [
  'assets/codescope-demo.mp4',
  'assets/demo.mp4',
  'assets/X2Twitter.com_6YOPJo5631FILApu_720p.mp4',
];

export function initDemo() {
  const stage = qs('[data-demo]');
  if (!stage) return;

  const video = qs('[data-demo-video]', stage);
  const fallback = qs('[data-demo-fallback]', stage);
  if (!video || !fallback) return;

  let index = 0;

  const tryNext = () => {
    if (index >= VIDEO_CANDIDATES.length) {
      stage.dataset.demoState = 'fallback';
      video.hidden = true;
      fallback.hidden = false;
      return;
    }

    const candidate = VIDEO_CANDIDATES[index];
    index += 1;

    const onLoaded = () => {
      video.removeEventListener('error', onError);
      stage.dataset.demoState = 'video';
      stage.classList.add('has-video');
      video.hidden = false;
      fallback.hidden = true;
    };

    const onError = () => {
      video.removeEventListener('loadedmetadata', onLoaded);
      video.removeAttribute('src');
      tryNext();
    };

    video.addEventListener('loadedmetadata', onLoaded, { once: true });
    video.addEventListener('error', onError, { once: true });

    video.src = candidate;
    video.load();
  };

  tryNext();
}
