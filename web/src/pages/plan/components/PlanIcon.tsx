const paths = {
  door: 'M5 21V3h14v18M5 3l10 3v15H5m7-8h.01',
  window: 'M4 4h16v16H4zM12 4v16M4 12h16',
  radiator: 'M5 6v12m4-12v12m4-12v12m4-12v12M3 9h2m12 6h4',
  reserved: 'M4 8V4h4m8 0h4v4m0 8v4h-4M8 20H4v-4',
  furniture: 'M4 20V5h16v15M4 14h16M7 8h4v4H7zM20 17H4',
  trash: 'M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
  back: 'M14 5l-7 7 7 7',
  measure: 'M3 16L16 3l5 5L8 21zM8 11l3 3m1-7l3 3m1-7l3 3M4 15l3 3',
  rotateLeft: 'M4 10a8 8 0 1 1 1 8M4 4v6h6',
  rotateRight: 'M20 10a8 8 0 1 0-1 8M20 4v6h-6',
}
export function PlanIcon({ name }: { name: keyof typeof paths }) {
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name]} /></svg>
}
