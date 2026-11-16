// Runs before every test file: Testing Library's DOM matchers and the browser APIs jsdom does not provide.
// Test files that opt into the node environment (`@jest-environment node`) have no window, so the browser polyfills are skipped there.
// The polyfills sit on the window's prototype so a test that deletes the own property still finds them (the module is cached).
import '@testing-library/jest-dom';

if (typeof window !== 'undefined') {
  const target: any = Object.getPrototypeOf(window) ?? window;
  if (!window.matchMedia) {
    target.matchMedia = (query: string) => ({ matches: false, media: query, onchange: null, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {}, dispatchEvent: () => false });
  }
  if (!(window as any).ResizeObserver) {
    target.ResizeObserver = class { observe() {} unobserve() {} disconnect() {} };
  }
  if (!window.scrollTo || String(window.scrollTo).includes('not implemented')) window.scrollTo = (() => undefined) as typeof window.scrollTo;
}
