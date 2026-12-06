import type { CatalogueProductView, CatalogueView } from '../../../schema/ts/roomcraft'
import records from './products.json'

/** Local presentation fixture. This module has no production catalogue or solver effects. */
export const localProducts: CatalogueProductView[] = records.filter(product => product.photo.startsWith('/')).map(product => {
  const category = product.kind === 'shelf' ? 'shelving' : product.kind === 'armchair' ? 'armchair' : product.kind
  const id = 'local_' + product.id
  return {
    facts: { product_id: id, variant_id: product.id, category, merchandise_cents: product.priceCents,
      width_cm: Math.ceil(product.width), depth_cm: Math.ceil(product.depth), height_cm: Math.ceil(product.height),
      product_url: product.url, source_attribute_tags: [product.style.toLowerCase()], untrusted_retailer_text: product.sourceTitle,
      configuration_note: product.note || product.finish },
    title: product.name + ' - ' + product.category,
    retailer_id: product.retailer.toLowerCase().replaceAll('ö', 'oe'), colour_label: product.finish,
    image_url: product.photo, image_alt: `${product.name}, ${product.finish}`,
    photo_status: 'ready' as const, compatible_variant_product_ids: [id], price_checked_at: product.observedAt,
  }
})

export const localCatalogue: CatalogueView = {
  catalogue_snapshot: 'local_presentation_snapshot', bundle_id: 'local_presentation', products: localProducts,
  available_categories: [...new Set(localProducts.map(product => product.facts.category))], excluded: {}, assessed_at: '2026-12-06T00:00:00Z',
}
export const productArtwork = Object.fromEntries(records.filter(product => product.photo.startsWith('/')).flatMap(product => [[product.name, product.art], [product.name + ' - ' + product.category, product.art]]))
