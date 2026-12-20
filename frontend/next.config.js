// The service worker is public/sw.js, written by hand. Do not add next-pwa: its
// build step overwrote that file with one that stored every API response,
// resumes included, for 24 hours under the URL alone, across sign-outs.

// Do not add `i18n` either: it is for the Pages Router, and with it every
// prerendered [slug] page here answers 404 in production.

/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  // The container image needs it; `next start` does not work with it.
  output: process.env.NEXT_OUTPUT === 'standalone' ? 'standalone' : undefined,
  headers: async () => [
    {
      source: '/:path*',
      headers: [
        { key: 'X-Content-Type-Options', value: 'nosniff' },
        { key: 'X-Frame-Options', value: 'DENY' },
        { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
        { key: 'Permissions-Policy', value: 'camera=(self), microphone=(self), geolocation=()' },
      ],
    },
  ],
  // The public job board is switched off (feature-registry.yaml, jobs.board):
  // its API needs an account, and nothing receives an application. The pages
  // stay in the code for HIRE-004. Temporary, so browsers do not remember it.
  redirects: async () => [
    { source: '/jobs', destination: '/products/jobs', permanent: false },
    { source: '/jobs/:path*', destination: '/products/jobs', permanent: false },
  ],
};

module.exports = nextConfig;
