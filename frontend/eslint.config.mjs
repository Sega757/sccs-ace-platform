import nextVitals from 'eslint-config-next/core-web-vitals';

const config = [
  ...nextVitals,
  {
    // The control panel is a demo that hydrates built-in sample data in an effect.
    // Remove this override when it is switched to real API data.
    files: ['pages/index.tsx'],
    rules: { 'react-hooks/set-state-in-effect': 'off' },
  },
  { ignores: ['.next/**', 'node_modules/**', 'next-env.d.ts'] },
];

export default config;
