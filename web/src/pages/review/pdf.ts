import type { RoomDraft } from '../plan/model/room'
import type { ReviewRow } from './preview'
import { floorArea } from './preview'
import { conceptText, conceptTitle, concepts, styleTags } from './copy'
import { dimensions, euro } from './review'

type PdfInput = {
  room: RoomDraft; rows: ReviewRow[]; planImage: string
  total: number; budget: number; draft: boolean
}

/** Local assets only. Missing artwork must not remove a product from the list. */
async function productImage(source: string): Promise<string | null> {
  if (!source) return null
  try {
    const image = new Image(); image.src = source; await image.decode()
    const canvas = document.createElement('canvas'); canvas.width = canvas.height = 128
    const ctx = canvas.getContext('2d')!
    ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, 128, 128)
    const scale = 128 / Math.max(image.naturalWidth, image.naturalHeight)
    const w = image.naturalWidth * scale, h = image.naturalHeight * scale
    ctx.drawImage(image, (128 - w) / 2, (128 - h) / 2, w, h)
    return canvas.toDataURL('image/png')
  } catch { return null }
}

/** Build a downloadable A4 document from the same immutable values shown in Review. */
export async function createReviewPdf({ room, rows, planImage, total, budget, draft }: PdfInput) {
  const [{ jsPDF }, { autoTable }] = await Promise.all([import('jspdf'), import('jspdf-autotable')])
  const pdf = new jsPDF({ format: 'a4', unit: 'mm', compress: true })
  pdf.setProperties({ title: `RoomCraft - ${room.name || 'My room'}`, subject: draft ? 'Design preview with sample estimates' : 'Verified room plan' })
  const added = rows.filter(item => !item.owned)
  const images = await Promise.all(added.map(item => productImage(item.image)))
  const ink = '#282725', muted = '#77736e', accent = '#765037', line = '#e4e1dc'
  function text(value: string, x: number, y: number, size = 9, color = ink, bold = false, width?: number) {
    pdf.setFont('helvetica', bold ? 'bold' : 'normal').setFontSize(size).setTextColor(color)
    pdf.text(width ? pdf.splitTextToSize(value, width) : value, x, y)
  }
  function box(x: number, y: number, w: number, h: number, fill = '#ffffff') {
    pdf.setFillColor(fill).setDrawColor(line).setLineWidth(.25).roundedRect(x, y, w, h, 1, 1, 'FD')
  }
  text('RoomCraft', 14, 17, 10, accent, true)
  text(room.name || 'My room', 14, 29, 22, ink, false, 180)
  text('Your ideas, brought together in one plan.', 14, 37, 9, muted)
  pdf.setDrawColor('#b09a85').line(14, 42, 196, 42)

  box(14, 48, 182, 65)
  text('Your room concept (AI)', 18, 55, 7.5, accent)
  text(`${conceptTitle} (AI)`, 18, 63, 12, ink, true, 104)
  text(`${conceptText} (AI)`, 18, 70, 8, muted, false, 102)
  text(`${styleTags} (AI)`, 18, 93, 7, muted)
  pdf.setDrawColor(line).line(128, 53, 128, 96)
  text('Estimated total incl. delivery', 133, 59, 7.5, muted)
  const amount = euro(total)
  pdf.setFont('helvetica', 'bold').setFontSize(22)
  const amountSize = Math.min(22, 22 * 58 / Math.max(58, pdf.getTextWidth(amount)))
  text(amount, 133, 72, amountSize, accent, true)
  text(`of ${euro(budget)} budget`, 133, 80, 8, muted)
  pdf.setFillColor('#eeeae4').rect(133, 85, 58, 1.3, 'F')
  const ratio = budget > 0 ? total / budget : total ? 1 : 0
  pdf.setFillColor(total > budget ? '#af5544' : '#997656').rect(133, 85, Math.min(1, ratio) * 58, 1.3, 'F')
  text(budget > 0 ? `${Math.round(ratio * 100)}% of budget` : 'No budget set', 133, 92, 7, muted)
  text(`${euro(Math.abs(budget - total))} ${total > budget ? 'over budget' : 'remaining'}`, 133, 97, 7, total > budget ? '#a04434' : accent, true)
  pdf.setFillColor('#faf9f7').rect(14.2, 100, 181.6, 12.8, 'F')
  for (const [index, [value, label]] of [[`${floorArea(room).toFixed(2)} m²`, 'Floor area'], [String(added.length), 'New furniture pieces'], ['Scandinavian', 'Room style']].entries()) {
    text(value, 18 + index * 60, 105, 10, ink, true)
    text(label, 18 + index * 60, 110, 7, muted)
  }

  box(14, 119, 104, 82); box(122, 119, 74, 82)
  text('Your final room plan', 18, 126, 9, ink, true)
  pdf.addImage(planImage, 'PNG', 16, 131, 100, 65)
  text('From ideas to your room (AI)', 126, 126, 9, ink, true)
  concepts.forEach(([title, detail], index) => {
    const y = 136 + index * 17
    text(`${String(index + 1).padStart(2, '0')}  ${title} (AI)`, 126, y, 7.5, accent, true, 66)
    text(`${detail} (AI)`, 126, y + 5, 7.2, muted, false, 65)
  })
  const width = Math.max(...room.outline.map(point => point.x_cm)), depth = Math.max(...room.outline.map(point => point.y_cm))
  text(`${width} × ${depth} cm  ·  Ceiling ${room.ceiling_height_cm} cm`, 126, 195, 7.5, ink)

  text('Your shopping list', 14, 206, 10, ink, true)
  let bottom = 212
  autoTable(pdf, {
    startY: 210, margin: { left: 14, right: 14, bottom: 17 },
    head: [['Furniture', 'Seller', 'Width × depth × height', 'Price']],
    body: added.map((item, index) => [
      { content: `${String(index + 1).padStart(2, '0')}  ${item.name}${item.description ? `\n${item.description}` : ''}`, styles: { cellPadding: { left: images[index] ? 16 : 3, right: 3, top: 2, bottom: 2 } } },
      item.store || '—', dimensions(item), item.unpriced ? 'Not priced' : euro(item.price),
    ]),
    theme: 'grid', rowPageBreak: 'avoid',
    styles: { font: 'helvetica', fontSize: 8, lineColor: line, lineWidth: .2, textColor: ink, cellPadding: 2, minCellHeight: 12 },
    headStyles: { fillColor: '#faf9f7', textColor: muted, fontStyle: 'normal', minCellHeight: 8 },
    columnStyles: { 0: { cellWidth: 83 }, 1: { cellWidth: 24 }, 2: { cellWidth: 48 }, 3: { cellWidth: 27, halign: 'right' } },
    didDrawCell: data => {
      if (data.section !== 'body' || data.column.index !== 0) return
      const image = images[data.row.index], item = added[data.row.index]
      if (image) pdf.addImage(image, 'PNG', data.cell.x + 3, data.cell.y + 1, 10, 10)
      if (item.url) pdf.link(data.cell.x, data.cell.y, data.cell.width, data.cell.height, { url: item.url })
    },
    didDrawPage: data => { bottom = data.cursor?.y ?? bottom },
  })
  if (!added.length) { text('No new furniture yet.', 14, 225, 9, muted); bottom = 230 }
  if (bottom + 25 > 280) { pdf.addPage(); bottom = 18 }
  const subtotal = added.reduce((sum, item) => sum + item.price, 0)
  const delivery = added.reduce((sum, item) => sum + item.delivery, 0)
  for (const [index, [label, value]] of [['Furniture subtotal', euro(subtotal)], ['Estimated delivery', euro(delivery)], ['Estimated total', euro(total)]].entries()) {
    text(label, 125, bottom + 7 + index * 6, 9, muted)
    pdf.setFont('helvetica', index === 2 ? 'bold' : 'normal').setFontSize(index === 2 ? 11 : 9).setTextColor(index === 2 ? accent : ink)
    pdf.text(value, 196, bottom + 7 + index * 6, { align: 'right' })
  }
  if (added.some(item => item.unpriced)) text('Some pieces are not priced; totals include priced pieces only.', 14, bottom + 25, 7, muted)
  for (let page = 1; page <= pdf.getNumberOfPages(); page++) {
    pdf.setPage(page); text('RoomCraft / My room', 14, 289, 7, muted)
    text(`${page} / ${pdf.getNumberOfPages()}`, 185, 289, 7, muted)
  }
  return pdf
}
