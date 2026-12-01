/** Only app/not-found.tsx emits this DOM marker. It disappears with that page. */
export function hasNotFoundPage(): boolean {
  return typeof document !== "undefined" && document.querySelector('[data-relaymark-not-found]') !== null;
}
