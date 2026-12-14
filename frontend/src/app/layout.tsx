import type { Metadata, Viewport } from 'next';
import './globals.css';
import { ServiceWorkerRegister, InstallPrompt } from '@/components/pwa';

export const metadata: Metadata = {
  metadataBase: new URL('https://airos.io'),
  title: {
    default: 'AIROS — Talent & Work Intelligence',
    template: '%s | AIROS',
  },
  // No unverified outcome claims (speed, accuracy, customer counts).
  description:
    'Evidence-first talent and work intelligence. Discover genuine opportunities, demonstrate real skills and build better hiring workflows. Opportunity meets capability.',
  keywords: [
    'evidence-based hiring',
    'technical assessment',
    'skills evidence',
    'candidate workspace',
    'recruitment software',
  ],
  authors: [{ name: 'AIROS, a Jabady product' }],
  creator: 'Jabady',
  applicationName: 'AIROS',
  manifest: '/manifest.json',
  appleWebApp: {
    capable: true,
    statusBarStyle: 'default',
    title: 'AI-ROS',
  },
  formatDetection: { telephone: false, email: false, address: false },
  openGraph: {
    type: 'website',
    locale: 'en_US',
    url: 'https://airos.io',
    title: 'AIROS — Talent & Work Intelligence',
    description: 'Evidence-first hiring and career tools. Opportunity meets capability.',
    siteName: 'AIROS',
    images: [{ url: '/og.png', width: 1200, height: 630, alt: 'AIROS' }],
  },
  twitter: {
    card: 'summary_large_image',
    title: 'AIROS — Talent & Work Intelligence',
    description: 'Evidence-first hiring and career tools.',
    images: ['/og.png'],
  },
  robots: {
    index: true,
    follow: true,
    googleBot: { index: true, follow: true, 'max-image-preview': 'large' },
  },
  icons: {
    icon: [{ url: '/favicon.svg', type: 'image/svg+xml' }],
    apple: '/favicon.svg',
  },
};

export const viewport: Viewport = {
  width: 'device-width',
  initialScale: 1,
  maximumScale: 5,
  themeColor: [
    { media: '(prefers-color-scheme: light)', color: '#F7F9FC' },
    { media: '(prefers-color-scheme: dark)', color: '#101D31' },
  ],
};

const THEME_INIT_SCRIPT = `
(function() {
  try {
    var t = localStorage.getItem('airos_theme');
    var mode = t ? JSON.parse(t).state ? JSON.parse(t).state.theme : null : null;
    if (!mode) mode = 'system';
    var resolved = mode;
    if (mode === 'system') {
      resolved = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    }
    var root = document.documentElement;
    if (resolved === 'dark') {
      root.classList.add('dark');
      root.style.colorScheme = 'dark';
    } else {
      root.classList.remove('dark');
      root.style.colorScheme = 'light';
    }
    var loc = localStorage.getItem('airos_locale');
    if (loc) {
      try {
        var locale = (JSON.parse(loc).state && JSON.parse(loc).state.locale) || 'en';
        root.lang = locale;
        var rtlLocales = ['ar', 'he', 'fa', 'ur'];
        root.dir = rtlLocales.indexOf(locale) !== -1 ? 'rtl' : 'ltr';
      } catch (e) { root.lang = 'en'; root.dir = 'ltr'; }
    } else {
      root.dir = 'ltr';
    }
  } catch (e) {}
})();
`;

const STRUCTURED_DATA = JSON.stringify({
  '@context': 'https://schema.org',
  '@graph': [
    {
      '@type': 'Organization',
      '@id': 'https://airos.io/#organization',
      name: 'AIROS',
      url: 'https://airos.io',
      logo: 'https://airos.io/favicon.svg',
      parentOrganization: { '@type': 'Organization', name: 'Jabady' },
    },
    {
      '@type': 'SoftwareApplication',
      name: 'AIROS — Talent & Work Intelligence',
      applicationCategory: 'BusinessApplication',
      operatingSystem: 'Web',
      description: 'Evidence-first hiring and career tools. Opportunity meets capability.',
    },
  ],
});

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
        <link rel="manifest" href="/manifest.json" />
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: STRUCTURED_DATA }}
        />
      </head>
      <body className="antialiased">
        {children}
        <ServiceWorkerRegister />
        <InstallPrompt />
      </body>
    </html>
  );
}
