import { renderToStaticMarkup } from 'react-dom/server'
import { Artwork, Materials } from '../src/studio/Artwork'
import { planColours, type DrawingProduct } from '../src/studio/finishes'

type Row = DrawingProduct & {
  facts: { product_id: string }
  source_hash: string | null
  capture?: string | null
  compatible_variant_product_ids: string[]
}

const css = `
  body { margin: 3vw; color: #2e2a26; background: #f7f5f2; font: 15px/1.45 system-ui }
  h1 { letter-spacing: -.04em; font-size: 30px; margin: 0 }
  main { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px,1fr)); gap: 12px }
  article { background: white; padding: 18px; border-radius: 12px; break-inside: avoid }
  article > svg { display: block; margin: auto; filter: drop-shadow(1px 2px 2px #30201029) }
  code, pre, article { overflow-wrap: anywhere; white-space: normal }
  pre { background: #f7f5f2; padding: 10px; white-space: pre-wrap }
  p, summary { color: #635c56 }
  summary { cursor: pointer; margin-top: 12px }
  b { color: #903e13 }
  i { display: inline-block; vertical-align: middle; width: 18px; height: 18px;
      border-radius: 50%; border: 1px solid #0003; margin-right: 4px }
`

export function drawingSheet({products, catalogue_snapshot}: {products: Row[], catalogue_snapshot: string}) {
  const rows = products.map(product => {
    const { product_id, width_cm, depth_cm } = product.facts
    const drawing = <svg width="140" height="110" viewBox={`0 0 ${width_cm} ${depth_cm}`}>
      <Artwork product={product}/>
    </svg>
    const paint = planColours(product)
    const issues = []
    if (!product.source_hash) issues.push('Missing exact photo')
    if (paint.source === 'unknown') issues.push('Unknown finish')
    if (paint.shape === 'generic') issues.push('Generic drawing for new category')
    const svg = renderToStaticMarkup(drawing).replace(/#[\da-f]{6}/gi, hex => hex.toLowerCase())
    return { product, product_id, drawing, svg, paint, issues }
  })
  const byId = new Map(rows.map(row => [row.product_id, row]))
  let pairs = 0, same = 0
  for (const row of rows) {
    for (const id of row.product.compatible_variant_product_ids) {
      const other = byId.get(id)
      if (!other || id <= row.product_id || other.product.colour_label === row.product.colour_label) continue
      pairs++
      if (row.svg === other.svg) {
        row.issues.push('Same drawing as ' + id)
        other.issues.push('Same drawing as ' + row.product_id)
        same++
      }
    }
  }
  rows.sort((a,b) => b.issues.length - a.issues.length ||
    Number(!!b.product.capture) - Number(!!a.product.capture) ||
    a.product.facts.category.localeCompare(b.product.facts.category) ||
    a.product.title.localeCompare(b.product.title))
  const report = {
    products: rows.length, pairs, same, flagged: rows.filter(r => r.issues.length).length,
    titleFallbacks: rows.filter(r => r.paint.source === 'title').length,
    corrections: rows.filter(r => r.paint.source === 'override').length,
    checkedCaptures: rows.filter(r => r.product.capture).length,
  }
  const html = '<!doctype html>' + renderToStaticMarkup(<html lang="en"><head>
    <meta charSet="utf-8"/><meta httpEquiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'"/>
    <meta name="viewport" content="width=device-width, initial-scale=1"/>
    <title>RoomCraft · Catalogue drawings</title><style>{css}</style>
  </head><body>
    <svg width="0" height="0"><Materials/></svg>
    <h1>Catalogue drawings</h1>
    <p>{report.products} products · {report.flagged} flagged · {pairs} finish pairs · {same} identical drawings across different finishes</p>
    <p>Compare each drawing with the exact captured photo. Swatches show frame then surface.
      A drawing check does not approve a product, photo rights or fit.</p>
    <main>{rows.map(({product, product_id, drawing, paint, issues}) => <article key={product_id}>
      <code>{product_id}</code>
      {product.capture && <p>Matched <code>{product.capture}</code></p>}
      {drawing}
      <strong>{product.title}</strong>
      <div>{product.facts.width_cm} × {product.facts.depth_cm} cm</div>
      <p>{product.colour_label || 'No finish label'} · {paint.source}</p>
      <i style={{background:paint.frame}}/>{paint.frame} · <i style={{background:paint.surface}}/>{paint.surface}
      {issues.length > 0 && <p><b>{issues.join(' · ')}</b></p>}
      {product.source_hash && <details><summary>Reference hash and correction</summary>
        <p>Only add this to the matching media record if a colour needs correcting.</p>
        <pre>{JSON.stringify({plan_finish: {product_id, source_hash:product.source_hash,
          colours:{frame:paint.frame,surface:paint.surface}}}, null, 2)}</pre>
      </details>}
    </article>)}</main>
    <p>Catalogue <code>{catalogue_snapshot}</code></p>
  </body></html>)
  return {html, report}
}
