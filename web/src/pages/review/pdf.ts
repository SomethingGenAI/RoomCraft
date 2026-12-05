import type { RoomDraft } from '../plan/model/room'
import type { ReviewRow } from './preview'
import { floorArea } from './preview'
import { conceptText, conceptTitle, concepts, styleTags, samplePriceNote } from './copy'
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
  function header(title: string, subtitle: string) {
    text('RoomCraft', 14, 17, 10, accent, true)
    text(title, 14, 29, 22, ink, false, 180)
    text(subtitle, 14, 38, 9, muted)
    pdf.setDrawColor('#b09a85').line(14, 44, 196, 44)
  }
  header(room.name || 'My room', 'Your room, brought together in one plan.')
  text('Your room concept (Demo)', 14, 56, 8, accent)
  text(`${conceptTitle} (Demo)`, 14, 66, 15, ink, true, 182)
  text(`${conceptText} (Demo)`, 14, 75, 9, muted, false, 178)
  text(`${styleTags} (Demo)`, 14, 94, 8, muted)

  const width = Math.max(...room.outline.map(point => point.x_cm)), depth = Math.max(...room.outline.map(point => point.y_cm))
  box(14, 102, 182, 18, '#faf9f7')
  for (const [index, [value, label]] of [
    [`${floorArea(room).toFixed(2)} m\u00b2`, 'Floor area'],
    [`${width} \u00d7 ${depth} cm`, 'Room dimensions'],
    [`${room.ceiling_height_cm} cm`, 'Ceiling height'],
    ['Scandinavian (Demo)', 'Room style'],
  ].entries()) {
    text(value, 18 + index * 45.5, 110, 10, ink, true)
    text(label, 18 + index * 45.5, 116, 7.5, muted)
  }

  text('Your final room plan', 14, 131, 10, ink, true)
  pdf.addImage(planImage, 'PNG', 14, 135, 182, 118.3)
  concepts.forEach(([title, detail], index) => {
    const x = 14 + index * 62
    text(`${title} (Demo)`, x, 262, 8, accent, true, 58)
    text(`${detail} (Demo)`, x, 269, 8, muted, false, 57)
  })

  pdf.addPage()
  header('Your furniture & costs', room.name || 'My room')
  box(14, 54, 182, 48, '#faf9f7')
  text('Estimated total incl. delivery', 20, 64, 8, muted)
  const amount = euro(total)
  pdf.setFont('helvetica', 'bold').setFontSize(25)
  const amountSize = Math.min(25, 25 * 78 / Math.max(78, pdf.getTextWidth(amount)))
  text(amount, 20, 79, amountSize, accent, true)
  text(`${added.length} new furniture ${added.length === 1 ? 'piece' : 'pieces'}`, 20, 94, 9, muted)
  text(`Budget: ${euro(budget)}`, 116, 66, 10, ink, true)
  const ratio = budget > 0 ? total / budget : total ? 1 : 0
  pdf.setFillColor('#eeeae4').rect(116, 73, 73, 1.5, 'F')
  pdf.setFillColor(total > budget ? '#af5544' : '#997656').rect(116, 73, Math.min(1, ratio) * 73, 1.5, 'F')
  text(budget > 0 ? `${Math.round(ratio * 100)}% of budget` : 'No budget set', 116, 83, 8, muted)
  text(`${euro(Math.abs(budget - total))} ${total > budget ? 'over budget' : 'remaining'}`, 116, 94, 9, total > budget ? '#a04434' : accent, true)

  if (draft) text(samplePriceNote, 14, 109, 8, accent)

  text('Your shopping list', 14, 119, 12, ink, true)
  let bottom = 127
  autoTable(pdf, {
    startY: 126, margin: { left: 14, right: 14, bottom: 17 },
    head: [['Furniture', 'Seller', 'Width × depth × height', 'Price']],
    body: added.map((item, index) => [
      { content: `${String(index + 1).padStart(2, '0')}  ${item.name}${item.description ? `\n${item.description}` : ''}`, styles: { cellPadding: { left: images[index] ? 20 : 3, right: 3, top: 3, bottom: 3 } } },
      item.store || '—', dimensions(item), item.unpriced ? 'Not priced' : euro(item.price),
    ]),
    theme: 'grid', rowPageBreak: 'avoid',
    styles: { font: 'helvetica', fontSize: 9, lineColor: line, lineWidth: .2, textColor: ink, cellPadding: 3, minCellHeight: 18 },
    headStyles: { fillColor: '#faf9f7', textColor: muted, fontStyle: 'normal', minCellHeight: 10 },
    columnStyles: { 0: { cellWidth: 83 }, 1: { cellWidth: 24 }, 2: { cellWidth: 48 }, 3: { cellWidth: 27, halign: 'right' } },
    didDrawCell: data => {
      if (data.section !== 'body' || data.column.index !== 0) return
      const image = images[data.row.index], item = added[data.row.index]
      if (image) pdf.addImage(image, 'PNG', data.cell.x + 3, data.cell.y + 2, 14, 14)
      if (item.url) pdf.link(data.cell.x, data.cell.y, data.cell.width, data.cell.height, { url: item.url })
    },
    didDrawPage: data => { bottom = data.cursor?.y ?? bottom },
  })
  if (!added.length) { text('No new furniture yet.', 14, 151, 9, muted); bottom = 159 }
  if (bottom + 38 > 280) { pdf.addPage(); bottom = 18 }
  const subtotal = added.reduce((sum, item) => sum + item.price, 0)
  const delivery = added.reduce((sum, item) => sum + item.delivery, 0)
  for (const [index, [label, value]] of [['Furniture subtotal', euro(subtotal)], ['Estimated delivery', euro(delivery)], ['Estimated total', euro(total)]].entries()) {
    text(label, 125, bottom + 13 + index * 8, 9, muted)
    pdf.setFont('helvetica', index === 2 ? 'bold' : 'normal').setFontSize(index === 2 ? 11 : 9).setTextColor(index === 2 ? accent : ink)
    pdf.text(value, 196, bottom + 13 + index * 8, { align: 'right' })
  }
  if (added.some(item => item.unpriced)) text('Some pieces are not priced; totals include priced pieces only.', 14, bottom + 37, 7, muted)
  for (let page = 1; page <= pdf.getNumberOfPages(); page++) {
    pdf.setPage(page); text('RoomCraft / My room', 14, 289, 7, muted)
    if (draft) text(samplePriceNote, 91, 289, 7, muted)
    text(`${page} / ${pdf.getNumberOfPages()}`, 185, 289, 7, muted)
  }
  return pdf
}
