// Line-art weather icons for the big WeatherHero block, one per condition in lib/weather.js. They are
// drawn as SVG (not emoji) so they look the same on every device and take their color from the text
// color around them. The shapes follow the Lucide icon set (https://lucide.dev, ISC license).
const SHAPES = {
  clear: [
    'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8Z',
    'M12 2v2', 'M12 20v2', 'm4.93 4.93 1.41 1.41', 'm17.66 17.66 1.41 1.41',
    'M2 12h2', 'M20 12h2', 'm6.34 17.66-1.41 1.41', 'm19.07 4.93-1.41 1.41',
  ],
  partly_cloudy: [
    'M12 2v2', 'm4.93 4.93 1.41 1.41', 'M20 12h2', 'm19.07 4.93-1.41 1.41',
    'M15.947 12.65a4 4 0 0 0-5.925-4.128',
    'M13 22H7a5 5 0 1 1 4.9-6H13a3 3 0 0 1 0 6Z',
  ],
  cloudy: ['M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z'],
  rainy: ['M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242', 'M16 14v6', 'M8 14v6', 'M12 16v6'],
  snow: [
    'M12 12L12 2', 'M12 6l2.26 -2.26', 'M12 6l-2.26 -2.26',
    'M12 12L3.34 7', 'M6.8 9l-0.83 -3.09', 'M6.8 9l-3.09 0.83',
    'M12 12L3.34 17', 'M6.8 15l-3.09 -0.83', 'M6.8 15l-0.83 3.09',
    'M12 12L12 22', 'M12 18l-2.26 2.26', 'M12 18l2.26 2.26',
    'M12 12L20.66 17', 'M17.2 15l0.83 3.09', 'M17.2 15l3.09 -0.83',
    'M12 12L20.66 7', 'M17.2 9l3.09 0.83', 'M17.2 9l0.83 -3.09',
  ],

  windy: [
    'M17.7 7.7a2.5 2.5 0 1 1 1.8 4.3H2',
    'M9.6 4.6A2 2 0 1 1 11 8H2',
    'M12.6 19.4A2 2 0 1 0 14 16H2',
  ],
  fog: ['M4 14.899A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.242', 'M16 17H7', 'M17 21H9'],
}

export default function WeatherIcon({ condition, className = '' }) {
  const shapes = SHAPES[condition] || SHAPES.cloudy
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      className={className}
    >
      {shapes.map((d) => <path key={d} d={d} />)}
    </svg>
  )
}
