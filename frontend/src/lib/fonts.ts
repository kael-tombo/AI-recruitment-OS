import localFont from 'next/font/local';

// Served from our own origin, so no visitor address reaches a font host.

/** The interface. */
const display = localFont({
  src: '../../node_modules/@fontsource-variable/schibsted-grotesk/files/schibsted-grotesk-latin-wght-normal.woff2',
  weight: '400 900',
  variable: '--font-display',
  display: 'swap',
});

/** A person's own words: resumes, evidence, reasons. */
const voice = localFont({
  src: [
    { path: '../../node_modules/@fontsource-variable/newsreader/files/newsreader-latin-opsz-normal.woff2', style: 'normal' },
    { path: '../../node_modules/@fontsource-variable/newsreader/files/newsreader-latin-opsz-italic.woff2', style: 'italic' },
  ],
  weight: '200 800',
  variable: '--font-voice',
  display: 'swap',
  preload: false,
});

export const fontVariables = `${display.variable} ${voice.variable}`;
