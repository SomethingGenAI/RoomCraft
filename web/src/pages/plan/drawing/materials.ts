/** Decorative oak boards in room coordinates. They never add objects or change geometry. */
export function drawOakFloor(ctx: CanvasRenderingContext2D, width: number, depth: number) {
  ctx.save()
  ctx.beginPath(); ctx.rect(0, 0, width, depth); ctx.clip()
  const tones = ['#f0e2cc', '#f4e9d8', '#eedfc7', '#f2e5d2', '#f5ead9']
  for (let row = 0; row * 14 < depth; row++) {
    const y = row * 14
    ctx.fillStyle = tones[row % tones.length]; ctx.fillRect(0, y, width, 14)
    ctx.strokeStyle = '#b9956c45'; ctx.lineWidth = .55
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(width, y); ctx.stroke()
    for (let x = (row * 53) % 135; x < width; x += 135) {
      ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y + 14); ctx.stroke()
    }
    for (let grain = 1; grain < 10; grain++) {
      ctx.strokeStyle = grain % 3 ? '#a979451e' : '#fff9e885'; ctx.lineWidth = .35
      ctx.beginPath(); ctx.moveTo(0, y + grain * 1.3)
      for (let x = 0; x < width; x += 90) {
        ctx.bezierCurveTo(x + 25, y + grain * 1.3 + 1, x + 65, y + grain * 1.3 - 1, x + 90, y + grain * 1.3)
      }
      ctx.stroke()
    }
  }
  ctx.restore()
}
