// SVG icons copied from the supplied hybrid reference.
const icons = {
  compare: <><rect x="3" y="4" width="18" height="16" rx="1"/><path d="M12 4v16"/></>,
  chat: <><path d="M21 11a8 8 0 0 1-8 8H5l-3 3 2-7a8 8 0 1 1 17-4Z"/><path d="M8 10h8m-8 4h5"/></>,
  spark: <><path d="m12 3 2.5 6.5L21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5z"/></>,
  send: <><path d="m3 3 18 9-18 9 4-9zm4 9h14"/></>,
  photo: <><rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8" cy="9" r="1.5"/><path d="m3 17 5-5 4 4 4-6 5 7"/></>,
  door: <><path fill="#f2e4cf" stroke="#96734d" d="M5 21V3h14v18Z"/><path fill="#d5b083" stroke="#96734d" d="M5 3l10 3v15H5Z"/><path stroke="#fff0d6" strokeWidth="1" d="M8 7v11"/><circle cx="12" cy="13" r=".8" fill="#77583b" stroke="none"/></>,
  window: <><rect x="3" y="3" width="18" height="18" rx=".5" fill="#edf3f2" stroke="#69858f"/><path fill="#93cddd" stroke="none" d="M5 5h14v14H5Z"/><path stroke="#f8fcfc" d="M12 4v16M4 12h16"/><path stroke="#d6f1f7" strokeWidth="1" d="m7 9 2-2m6 10 2-2"/></>,
  radiator: <><path stroke="#7f8e78" d="M5 19v2m14-2v2"/><rect x="3" y="5" width="18" height="14" rx="1.5" fill="#e6ebdf" stroke="#7f8e78"/><path stroke="#a0ae94" strokeWidth="2" d="M7 7v10m5-10v10m5-10v10"/><path stroke="#fafbf5" strokeWidth=".8" d="M6 7v10m5-10v10m5-10v10"/></>,
  reserved: <><path fill="#f3c6bd" stroke="#a34f45" strokeDasharray="3 3" d="M4 4h16v16H4z"/><path stroke="#a34f45" strokeWidth="1" d="m4 12 8-8M4 18 14 8m-4 12L20 10m-4 10 4-4"/></>,
  trash: <><path d="M4 7h16M9 7V4h6v3m-9 0 1 14h10l1-14M10 10v7m4-7v7"/></>,
  back: <><path d="m14 6-6 6 6 6"/></>,
  right: <><path d="m9 6 6 6-6 6"/></>,
  measure: <><path d="m3 16 13-13 5 5L8 21zM7 12l3 3m1-7 3 3m1-7 3 3"/></>,
  rotateLeft: <><path d="M3 11a9 9 0 1 1 3 7M3 4v7h7"/></>,
  rotateRight: <><path d="M21 11a9 9 0 1 0-3 7m3-14v7h-7"/></>,
  select: <><path d="m5 3 14 10-7 1-3 7z"/></>,
  hand: <><path d="M8 13V6a1.5 1.5 0 0 1 3 0v5-7a1.5 1.5 0 0 1 3 0v7-5a1.5 1.5 0 0 1 3 0v6-3a1.5 1.5 0 0 1 3 0v6a6 6 0 0 1-6 6h-1c-3 0-5-2-7-5l-2-3a1.5 1.5 0 0 1 2-2z"/></>,
  undo: <><path d="M8 5 3 10l5 5m-5-5h11a6 6 0 0 1 0 12" transform="translate(0 -2)"/></>,
  redo: <><path d="m16 5 5 5-5 5m5-5H10a6 6 0 0 0 0 12" transform="translate(0 -2)"/></>,
  minus: <><path d="M5 12h14"/></>,
  plus: <><path d="M5 12h14m-7-7v14"/></>,
  fit: <><path d="M9 4H4v5m11-5h5v5M4 15v5h5m11-5v5h-5"/></>,
  grid: <><rect x="4" y="4" width="16" height="16"/><path d="M4 9h16M4 15h16M9 4v16m6-16v16"/></>,
  furniture: <><path d="m12 3 10 5-10 5L2 8zm-10 9 10 5 10-5M2 16l10 5 10-5"/></>,
  cube: <><path d="m12 3 9 5v8l-9 5-9-5V8zm0 0v10m9-5-9 5-9-5m9 5v8"/></>,
  floorplan: <><rect x="3" y="3" width="18" height="18" rx="1"/><path d="M10 3v18m0-10h11m-5 0v5"/></>,
}
export function PlanIcon({ name }: { name: keyof typeof icons }) {
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.55" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{icons[name]}</svg>
}
