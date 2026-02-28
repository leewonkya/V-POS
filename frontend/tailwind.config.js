/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['DM Sans', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      colors: {
        primary: {
          50: '#F0FFF4',
          100: '#D8F3DC',
          200: '#B7E4C7',
          300: '#95D5B2',
          400: '#74C69D',
          500: '#52B788',
          600: '#40916C',
          700: '#2D6A4F',
          800: '#1E5631',
          900: '#1B4332',
        },
        secondary: {
          50: '#FDF8ED',
          100: '#FAF0D7',
          200: '#F3DFB0',
          300: '#EBCF8B',
          400: '#E0BE6A',
          500: '#D4A843',
          600: '#C49A3D',
          700: '#A67C2E',
          800: '#7B5E1A',
          900: '#5C4813',
        },
        navy: {
          50: '#F4F7FE',
          100: '#EDF2F7',
          200: '#E2E8F0',
          300: '#CBD5E0',
          400: '#A3AED0',
          500: '#8F9BBA',
          600: '#68769F',
          700: '#384262',
          800: '#2B3674',
          900: '#1B2559',
        },
        success: '#38A169',
        warning: '#D69E2E',
        danger: '#E53E3E',
        info: '#3182CE',
      },
      boxShadow: {
        'horizon-sm': '0px 2px 5.5px rgba(0, 0, 0, 0.02)',
        'horizon-md': '0px 3.5px 5.5px rgba(0, 0, 0, 0.04)',
        'horizon-lg': '0px 18px 40px rgba(112, 144, 176, 0.12)',
        'horizon-xl': '0px 24px 48px rgba(112, 144, 176, 0.18)',
      },
      borderRadius: {
        sm: '8px',
        md: '12px',
        lg: '16px',
        xl: '20px',
      },
      keyframes: {
        'fade-up': {
          '0%': { opacity: '0', transform: 'translateY(14px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        shimmer: {
          '100%': { transform: 'translateX(100%)' },
        },
      },
      animation: {
        'fade-up': 'fade-up 500ms cubic-bezier(0.19, 1, 0.22, 1) both',
        shimmer: 'shimmer 1.5s infinite',
      },
    },
  },
  plugins: [],
}
