/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: { sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'sans-serif'] },
      colors: {
        ink: { DEFAULT: '#14202e', soft: '#3d4a5e', muted: '#66727f', faint: '#98a2b3' },
        line: { DEFAULT: '#e5e9ef', strong: '#d2d9e3' },
        surface: { DEFAULT: '#ffffff', alt: '#f6f8fa', tint: '#f1f6f7' },
        accent: { DEFAULT: '#b4531f', hover: '#984419', soft: '#fbeee6', ring: '#e8b494' },
        haze: { DEFAULT: '#0b1118', 2: '#121b26', 3: '#1b2735' },
        inc: '#c2410c', dec: '#0f766e', assoc: '#64748b',
      },
      boxShadow: {
        card: '0 1px 2px rgba(20,32,46,.04), 0 4px 16px rgba(20,32,46,.05)',
        pop: '0 8px 30px rgba(20,32,46,.14)',
      },
      borderRadius: { xl: '12px', '2xl': '16px' },
    },
  },
  plugins: [],
}
