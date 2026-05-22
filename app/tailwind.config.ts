import type { Config } from 'tailwindcss'

const config: Config = {
  darkMode: ['class'],
  content: [
    './pages/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
    './app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        background: '#0B1120',
        surface: '#111827',
        'surface-elevated': '#1a2235',
        border: '#1e2d45',
        'border-subtle': '#162032',
        primary: {
          DEFAULT: '#2563EB',
          hover: '#1d4ed8',
          light: '#3b82f6',
          dark: '#1e40af',
        },
        accent: {
          DEFAULT: '#F59E0B',
          hover: '#d97706',
          light: '#fbbf24',
        },
        // Sport tints
        football: {
          DEFAULT: '#f59e0b',
          bg: '#1c150a',
          border: '#78350f',
          text: '#fbbf24',
        },
        basketball: {
          DEFAULT: '#3b82f6',
          bg: '#0a1225',
          border: '#1e3a8a',
          text: '#60a5fa',
        },
        baseball: {
          DEFAULT: '#22c55e',
          bg: '#0a1c0f',
          border: '#14532d',
          text: '#4ade80',
        },
        // Status colors
        success: '#22c55e',
        warning: '#f59e0b',
        error: '#ef4444',
        info: '#3b82f6',
        // Text
        'text-primary': '#f1f5f9',
        'text-secondary': '#94a3b8',
        'text-muted': '#64748b',
      },
      fontFamily: {
        heading: ['Bebas Neue', 'sans-serif'],
        subheading: ['Barlow Condensed', 'sans-serif'],
        body: ['Inter', 'sans-serif'],
        sans: ['Inter', 'sans-serif'],
      },
      fontSize: {
        'display-xl': ['4.5rem', { lineHeight: '1', letterSpacing: '0.05em' }],
        'display-lg': ['3.5rem', { lineHeight: '1', letterSpacing: '0.04em' }],
        'display-md': ['2.5rem', { lineHeight: '1.1', letterSpacing: '0.03em' }],
        'display-sm': ['2rem', { lineHeight: '1.1', letterSpacing: '0.03em' }],
      },
      borderRadius: {
        DEFAULT: '0.5rem',
        lg: '0.75rem',
        xl: '1rem',
        '2xl': '1.5rem',
      },
      boxShadow: {
        glow: '0 0 20px rgba(37, 99, 235, 0.15)',
        'glow-gold': '0 0 20px rgba(245, 158, 11, 0.15)',
        card: '0 4px 24px rgba(0, 0, 0, 0.4)',
        'card-hover': '0 8px 40px rgba(0, 0, 0, 0.5)',
      },
      backgroundImage: {
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
        'gradient-conic': 'conic-gradient(from 180deg at 50% 50%, var(--tw-gradient-stops))',
        'card-gradient': 'linear-gradient(135deg, #111827 0%, #0B1120 100%)',
        'blue-gradient': 'linear-gradient(135deg, #1e40af 0%, #2563eb 100%)',
        'gold-gradient': 'linear-gradient(135deg, #92400e 0%, #f59e0b 100%)',
      },
      keyframes: {
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
        fadeInUp: {
          '0%': { opacity: '0', transform: 'translateY(16px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideInLeft: {
          '0%': { opacity: '0', transform: 'translateX(-24px)' },
          '100%': { opacity: '1', transform: 'translateX(0)' },
        },
        slideInRight: {
          '0%': { opacity: '0', transform: 'translateX(24px)' },
          '100%': { opacity: '1', transform: 'translateX(0)' },
        },
        pulse: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.5' },
        },
        scaleIn: {
          '0%': { opacity: '0', transform: 'scale(0.95)' },
          '100%': { opacity: '1', transform: 'scale(1)' },
        },
        stagger: {
          '0%': { opacity: '0', transform: 'translateY(12px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
      animation: {
        shimmer: 'shimmer 2s linear infinite',
        'fade-in-up': 'fadeInUp 0.4s ease-out',
        'fade-in': 'fadeIn 0.3s ease-out',
        'slide-in-left': 'slideInLeft 0.3s ease-out',
        'slide-in-right': 'slideInRight 0.3s ease-out',
        'scale-in': 'scaleIn 0.2s ease-out',
        stagger: 'stagger 0.4s ease-out',
      },
      transitionDuration: {
        DEFAULT: '200ms',
      },
    },
  },
  plugins: [],
}
export default config
