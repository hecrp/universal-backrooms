// Absolute URLs for share tags. VITE_SITE_URL is set in vite.config.js (empty when unknown, e.g. locally).
const SITE_URL = import.meta.env.VITE_SITE_URL || '';

export const ogImage = (name) => `${SITE_URL}/og/${name}.png`;
export const pageUrl = (pathname) => `${SITE_URL}${pathname}`;
