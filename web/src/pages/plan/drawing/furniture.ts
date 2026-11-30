export type FurnitureKind = 'bed' | 'desk' | 'wardrobe' | 'shelf' | 'chair' | 'cabinet'

/** Labels choose an illustration; they never change a footprint. */
export function furnitureKind(label: string): FurnitureKind {
  return (['bed', 'wardrobe', 'shelf', 'chair', 'desk'] as const).find(kind => label.toLowerCase().includes(kind)) ?? 'cabinet'
}

/** One top-view symbol, reused in the plan and the furniture palette. */
export function drawFurniture(ctx: CanvasRenderingContext2D, kind: FurnitureKind, w: number, d: number) {
  const box = (x: number, y: number, width: number, depth: number, fill: string, radius = 4) => {
    ctx.beginPath(); ctx.roundRect(x * w, y * d, width * w, depth * d, radius)
    ctx.fillStyle = fill; ctx.fill(); ctx.stroke()
  }
  ctx.strokeStyle = '#a4a6ad'
  box(0, 0, 1, 1, kind === 'desk' ? '#efe3d2' : '#ede7df')
  if (kind === 'bed') {
    box(.075, .06, .85, .88, '#f7f8f9', 7)
    box(.16, .11, .68, .16, '#fdfdfd', 5)
    box(.19, .13, .62, .12, '#fff', 4)
    box(.09, .36, .82, .56, '#cdcfd4', 5)
    box(.1, .36, .8, .10, '#dddee1', 2)
    ctx.strokeStyle = '#e4e5e8'
    ctx.beginPath(); ctx.moveTo(.13 * w, .49 * d); ctx.lineTo(.13 * w, .87 * d)
    ctx.moveTo(.87 * w, .49 * d); ctx.lineTo(.87 * w, .87 * d); ctx.stroke()
  } else if (kind === 'wardrobe') {
    box(.12, .12, .35, .73, '#f2f3f4'); box(.53, .12, .35, .73, '#f2f3f4')
    box(.40, .58, .048, .12, '#909297', 1); box(.55, .58, .048, .12, '#909297', 1)
  } else if (kind === 'desk') {
    box(.28, .17, .44, .12, '#fff8ee'); box(.39, .32, .22, .07, '#d7bea1', 2)
    box(.2, .78, .6, .05, '#e5d4bd', 1)
  } else if (kind === 'chair') {
    box(.17, .18, .66, .65, '#f1f1f2', 7); box(.13, .09, .74, .27, '#c7c9cd', 5)
    box(.04, .3, .11, .5, '#d9dadd', 3); box(.85, .3, .11, .5, '#d9dadd', 3)
  } else if (kind === 'shelf') {
    for (let i = 0; i < 3; i++) box(.08 + i * .29, .12, .24, .76, '#fafafa', 1)
  } else {
    box(.1, .1, .8, .8, '#f1ede6')
    box(.43, .73, .14, .035, '#b8afa0', 1)
  }
}
