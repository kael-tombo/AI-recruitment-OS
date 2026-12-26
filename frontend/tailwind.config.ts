import type { Config } from 'tailwindcss';

const TEAL = {
  50: '#eef8f7',
  100: '#d5efed',
  200: '#a9ddda',
  300: '#6ccbc5',
  400: '#35aba8',
  500: '#087e80',
  600: '#087e80',
  700: '#07686b',
  800: '#0a5356',
  900: '#0c4447',
  950: '#062b2e',
};
const STEEL = {
  50: '#f0f3f8',
  100: '#dfe6f0',
  200: '#c2cedf',
  300: '#9badc6',
  400: '#6f86a6',
  500: '#4f6789',
  600: '#3b5170',
  700: '#2c3f5b',
  800: '#1f2f47',
  900: '#15233a',
  950: '#0b1728',
};
const SLATE = {
  50: '#f7f9fc',
  100: '#eef2f7',
  200: '#d9e0e8',
  300: '#c0cad7',
  400: '#8493a8',
  500: '#5f6f85',
  600: '#526175',
  700: '#33445c',
  800: '#1e2f48',
  900: '#101d31',
  950: '#0b1728',
};

const config: Config = {
  content: ['./src/**/*.{js,ts,jsx,tsx,mdx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        // AIROS brand tokens — validated in docs/brand/BRAND_GUIDE.md.
        // navy #101D31 on off-white #F7F9FC: 16.03:1. White on teal #087E80: 4.88:1.
        airos: {
          navy: '#101D31',
          teal: '#087E80',
          paper: '#F7F9FC',
          slate: '#526175',
        },
        // Swap in dark mode; values in globals.css.
        site: {
          page: 'rgb(var(--site-page) / <alpha-value>)',
          panel: 'rgb(var(--site-panel) / <alpha-value>)',
          line: 'rgb(var(--site-line) / <alpha-value>)',
          text: 'rgb(var(--site-text) / <alpha-value>)',
          muted: 'rgb(var(--site-muted) / <alpha-value>)',
          accent: 'rgb(var(--site-accent) / <alpha-value>)',
          onaccent: 'rgb(var(--site-onaccent) / <alpha-value>)',
        },
        brand: TEAL,
        accent: STEEL,
        surface: { 0: '#ffffff', ...SLATE },
        // Older screens use these names. They resolve to the brand, so the
        // whole product looks like one product.
        blue: TEAL,
        sky: TEAL,
        cyan: TEAL,
        purple: STEEL,
        indigo: STEEL,
        violet: STEEL,
        pink: STEEL,
        gray: SLATE,
        ink: {
          primary: '#0f172a',
          secondary: '#475569',
          muted: '#64748b',
          disabled: '#94a3b8',
          inverse: '#ffffff',
        },
        success: {
          50: '#f0fdf4',
          500: '#22c55e',
          600: '#16a34a',
          700: '#15803d',
        },
        warning: {
          50: '#fffbeb',
          500: '#f59e0b',
          600: '#d97706',
          700: '#b45309',
        },
        danger: {
          50: '#fef2f2',
          500: '#ef4444',
          600: '#dc2626',
          700: '#b91c1c',
        },
        info: {
          50: '#eff6ff',
          500: '#3b82f6',
          600: '#2563eb',
          700: '#1d4ed8',
        },
      },
      fontFamily: {
        sans: ['var(--font-display)', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        display: ['var(--font-display)', 'ui-sans-serif', 'system-ui', 'sans-serif'],
        // A person's own words: resumes, evidence, reasons.
        voice: ['var(--font-voice)', 'ui-serif', 'Georgia', 'serif'],
      },
      fontSize: {
        'display-2xl': ['3.75rem', { lineHeight: '1', fontWeight: '800', letterSpacing: '-0.02em' }],
        'display-xl': ['3rem', { lineHeight: '1.05', fontWeight: '800', letterSpacing: '-0.02em' }],
        'display-lg': ['2.25rem', { lineHeight: '1.1', fontWeight: '700', letterSpacing: '-0.01em' }],
        'display-md': ['1.875rem', { lineHeight: '1.15', fontWeight: '700' }],
        'display-sm': ['1.5rem', { lineHeight: '1.2', fontWeight: '700' }],
        'body-lg': ['1.125rem', { lineHeight: '1.6' }],
        'body-md': ['1rem', { lineHeight: '1.6' }],
        'body-sm': ['0.875rem', { lineHeight: '1.55' }],
        'caption': ['0.75rem', { lineHeight: '1.4', fontWeight: '500' }],
      },
      spacing: {
        section: '4rem',
        page: '2rem',
        card: '1.5rem',
        field: '0.75rem',
      },
      boxShadow: {
        'elevation-1': '0 1px 2px 0 rgb(0 0 0 / 0.05)',
        'elevation-2': '0 4px 6px -1px rgb(0 0 0 / 0.08), 0 2px 4px -2px rgb(0 0 0 / 0.05)',
        'elevation-3': '0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.05)',
        'elevation-4': '0 20px 25px -5px rgb(0 0 0 / 0.12), 0 8px 10px -6px rgb(0 0 0 / 0.05)',
        brand: 'none',
        'brand-lg': 'none',
      },
      borderRadius: {
        sm: '0.375rem',
        md: '0.5rem',
        lg: '0.75rem',
        xl: '1rem',
        '2xl': '1.25rem',
        '3xl': '1.5rem',
      },
      keyframes: {
        'fade-in': {
          from: { opacity: '0', transform: 'translateY(8px)' },
          to: { opacity: '1', transform: 'translateY(0)' },
        },
        'slide-up': {
          from: { opacity: '0', transform: 'translateY(16px)' },
          to: { opacity: '1', transform: 'translateY(0)' },
        },
        'slide-down': {
          from: { opacity: '0', transform: 'translateY(-16px)' },
          to: { opacity: '1', transform: 'translateY(0)' },
        },
        'slide-in-left': {
          from: { opacity: '0', transform: 'translateX(-100%)' },
          to: { opacity: '1', transform: 'translateX(0)' },
        },
        'slide-in-right': {
          from: { opacity: '0', transform: 'translateX(100%)' },
          to: { opacity: '1', transform: 'translateX(0)' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
        'pulse-soft': {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.6' },
        },
        'scale-in': {
          from: { opacity: '0', transform: 'scale(0.95)' },
          to: { opacity: '1', transform: 'scale(1)' },
        },
      },
      animation: {
        'fade-in': 'fade-in 0.4s ease-out',
        'slide-up': 'slide-up 0.4s ease-out',
        'slide-down': 'slide-down 0.3s ease-out',
        'slide-in-left': 'slide-in-left 0.3s ease-out',
        'slide-in-right': 'slide-in-right 0.3s ease-out',
        shimmer: 'shimmer 2s linear infinite',
        'pulse-soft': 'pulse-soft 2s ease-in-out infinite',
        'scale-in': 'scale-in 0.2s ease-out',
      },
      backgroundImage: {
        'gradient-brand': 'linear-gradient(#087e80, #087e80)',
        'gradient-brand-soft': 'linear-gradient(#eef8f7, #eef8f7)',
        'gradient-mesh': 'none',
        'shimmer': 'linear-gradient(90deg, transparent, rgba(255,255,255,0.4), transparent)',
      },
      transitionTimingFunction: {
        'out-expo': 'cubic-bezier(0.19, 1, 0.22, 1)',
        'in-out-expo': 'cubic-bezier(0.87, 0, 0.13, 1)',
      },
    },
  },
  plugins: [],
};

export default config;
