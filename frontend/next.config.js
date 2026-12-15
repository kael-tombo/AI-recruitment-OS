// The service worker is public/sw.js, written by hand. Do not add next-pwa: its
// build step overwrote that file with one that stored every API response,
// resumes included, for 24 hours under the URL alone, across sign-outs.

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  i18n: {
    locales: ['en', 'fr', 'es'],
    defaultLocale: 'en',
  },
};

module.exports = nextConfig;
