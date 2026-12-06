import type { CatalogueProductView, CatalogueView } from '../../../schema/ts/roomcraft'
import records from './products.json'

// UI fixtures only. No delivery/clearance approval or solver eligibility is asserted.
export const localCatalogueEnabled = import.meta.env.MODE !== 'test' && import.meta.env.VITE_LOCAL_CATALOGUE !== 'false'
export const products: CatalogueProductView[] = records.map(record => ({
  facts: { product_id: 'local_' + record.id, variant_id: record.id,
    category: record.kind === 'shelf' ? 'shelving' : record.kind === 'lamp' ? 'lighting' : ['stool', 'wingchair'].includes(record.kind) ? 'chair' : record.kind === 'roundtable' ? 'side_table' : record.kind,
    merchandise_cents: record.priceCents, width_cm: Math.ceil(record.width), depth_cm: Math.ceil(record.depth), height_cm: Math.ceil(record.height),
    product_url: record.url, source_attribute_tags: [record.style.toLowerCase(), record.finish.toLowerCase()], untrusted_retailer_text: record.sourceTitle,
    configuration_note: record.note || record.finish },
  title: record.name + ' - ' + record.category, retailer_id: record.retailer.toLowerCase().replaceAll('ö', 'oe'), colour_label: record.finish,
  image_url: record.photo, image_alt: record.name + ', ' + record.finish,
  photo_status: 'rights_unconfirmed', price_checked_at: record.observedAt,
  compatible_variant_product_ids: records.filter(other => other.name === record.name && other.width === record.width && other.depth === record.depth).map(other => 'local_' + other.id),
}))
export const catalogue: CatalogueView = { catalogue_snapshot: 'local_furniture_v1', bundle_id: 'local_furniture', products,
  available_categories: [...new Set(products.map(product => product.facts.category))], excluded: {}, assessed_at: '2026-12-06T00:00:00Z' }
export const artworkByProduct = Object.fromEntries(records.map(record => ['local_' + record.id, record.art]))
export const artworkByLabel = Object.fromEntries(records.map(record => [record.name + ' - ' + record.category, record.art]))
