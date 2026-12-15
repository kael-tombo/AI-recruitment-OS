import localFont from 'next/font/local';

/** Headings. Served from our own origin, so no visitor address reaches a font host. */
export const displayFont = localFont({
  src: '../../node_modules/@fontsource-variable/schibsted-grotesk/files/schibsted-grotesk-latin-wght-normal.woff2',
  weight: '400 900',
  variable: '--font-display',
  display: 'swap',
});
