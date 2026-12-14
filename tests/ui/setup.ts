// Component test setup. Component tests opt into a DOM with `// @vitest-environment jsdom`; Node tests skip DOM setup.
import { afterEach } from 'vitest';

if (typeof window !== 'undefined') {
  const { cleanup } = await import('@testing-library/react');
  afterEach(() => {
    cleanup();
    localStorage.clear();
    if (location.hash) history.replaceState(null, '', location.pathname + location.search);
  });

  // jsdom lacks the layout APIs Radix measures with; stubs are enough because tests assert behaviour, not geometry.
  class ResizeObserverStub { observe() {} unobserve() {} disconnect() {} }
  globalThis.ResizeObserver ??= ResizeObserverStub as unknown as typeof ResizeObserver;
  window.scrollTo = () => undefined;
  Element.prototype.hasPointerCapture ??= () => false;
  Element.prototype.setPointerCapture ??= () => undefined;
  Element.prototype.releasePointerCapture ??= () => undefined;
  Element.prototype.scrollIntoView ??= () => undefined;
}
