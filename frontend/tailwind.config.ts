import type { Config } from 'tailwindcss';

const config: Config = {
  content: [
    './src/pages/**/*.{js,ts,jsx,tsx,mdx}',
    './src/components/**/*.{js,ts,jsx,tsx,mdx}',
    './src/app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        // Custom teal shades for task hierarchy
        task: {
          level0: 'transparent',
          level1: '#f0fdfa', // teal-50
          level2: '#ccfbf1', // teal-100
          level3: '#99f6e4', // teal-200
          level4: '#5eead4', // teal-300
        },
      },
    },
  },
  plugins: [],
};

export default config;
