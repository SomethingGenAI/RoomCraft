import type { CatalogueProductView } from '../../../../schema/ts/roomcraft'

export type ProductChoice = { product: CatalogueProductView }
export const productDragType = 'application/roomcraft-product'

/** Resolve only an exact current catalogue ID; never accept dragged facts or geometry. */
export function readProductDrop(data: DataTransfer, products: CatalogueProductView[] = []): ProductChoice | null {
  try {
    const choice = JSON.parse(data.getData(productDragType))
    const product = products.find(product => product.facts.product_id === choice.productId)
    return product ? { product } : null
  } catch { return null }
}

export const euro = (cents: number) => new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' }).format(cents / 100)
export function compatibleVariants(product: CatalogueProductView, products: CatalogueProductView[]): CatalogueProductView[] {
  return products.filter(option => option.facts.product_id === product.facts.product_id || product.compatible_variant_product_ids.includes(option.facts.product_id))
}
