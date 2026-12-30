import { onReady } from './modules/utils.js';
import { initBranding } from './modules/branding.js';
import { initNavigation } from './modules/navigation.js';
import { initTabs } from './modules/tabs.js';
import { initCopyButtons } from './modules/copy.js';
import { initDemo } from './modules/demo.js';
import { initDiscovery } from './modules/discovery.js';
import { initDocsToc } from './modules/docs.js';
import { initGsapAnimations } from './modules/animations.js';
import { initMotionEffects } from './modules/motion.js';

function runSafely(init) {
  try {
    const result = init();
    if (result && typeof result.catch === 'function') {
      result.catch((error) => console.error('[CodeScope]', error));
    }
  } catch (error) {
    console.error('[CodeScope]', error);
  }
}

onReady(() => {
  [
    initBranding,
    initNavigation,
    initTabs,
    initCopyButtons,
    initDemo,
    initDiscovery,
    initDocsToc,
    initGsapAnimations,
    initMotionEffects,
  ].forEach(runSafely);
});
