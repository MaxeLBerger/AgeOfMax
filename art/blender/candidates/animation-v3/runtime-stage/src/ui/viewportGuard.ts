/** Keep this query aligned with the full-screen rotate hint in index.html. */
export const PORTRAIT_BLOCK_QUERY = '(orientation: portrait) and (max-width: 820px)';

export function isPortraitBlocked(): boolean {
  return typeof window !== 'undefined' && typeof window.matchMedia === 'function'
    && window.matchMedia(PORTRAIT_BLOCK_QUERY).matches;
}

/** Observe only the active battle; returning to landscape never resumes it automatically. */
export function watchPortraitBlock(onBlocked: () => void): () => void {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return () => {};
  const query = window.matchMedia(PORTRAIT_BLOCK_QUERY);
  const changed = () => { if (query.matches) onBlocked(); };
  query.addEventListener('change', changed);
  changed();
  return () => query.removeEventListener('change', changed);
}
