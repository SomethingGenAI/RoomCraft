/// <reference types="node" />
import { readFileSync } from 'node:fs'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import type { CatalogueFile, CatalogueMedia } from '../../../schema/ts/roomcraft'
import { drawingSheet } from '../../scripts/drawing-sheet'
import { product } from '../api/planning.fixtures'
import { Artwork } from './Artwork'
import { planColours } from './finishes'
import { ProductDetails, ProductRow } from './Products'

afterEach(cleanup)

function chair(id: string, label: string) {
  const item = product(id, label, 4999)
  item.facts.category = 'chair'
  item.title = 'LISABO Chair - ' + label
  return item
}

test('the LISABO frame and the two-tone Tallmyra weave have separate colours', () => {
  const light = chair('light', 'ash/Tallmyra white/black')
  const dark = chair('dark', 'black/Tallmyra black/grey')
  const {container, rerender} = render(<Artwork product={light}/>)
  expect(container.querySelector('[stroke="#ddc29c"]')).toBeInTheDocument()
  expect(container.querySelector('[fill="#b4afa6"]')).toBeInTheDocument()
  expect(container.querySelector('[fill="url(#weave)"]')).toBeInTheDocument()
  rerender(<Artwork product={{...light, title:'LISABO Chair'}}/>)
  expect(container.querySelector('[fill="url(#weave)"]')).toBeInTheDocument()
  rerender(<Artwork product={dark}/>)
  expect(container.querySelector('[stroke="#302f30"]')).toBeInTheDocument()
  expect(container.querySelector('[fill="#4c4d54"]')).toBeInTheDocument()
  expect(planColours(chair('new_id','Ash / Tallmyra White / Black'))).toEqual(planColours(light))
})

test('the surface can come first, last or from a shared top design', () => {
  const lamp = product('lamp','brass/white',1000)
  lamp.facts.category = 'floor_lamp'
  const other = { ...lamp, title: 'RINGSTA / SKAFTET Floor lamp', colour_label: 'white/brass' }
  expect(planColours(lamp)).toEqual(planColours(other))
  expect(planColours(lamp)).toMatchObject({frame:'#bf9757',surface:'#f4f3ed'})
  const table = product('table','grey',1000)
  table.title = 'ÄMMARYD Side table - grey 59x40 cm'
  table.facts.category = 'side_table'
  expect(planColours(table)).toMatchObject({frame:'#9a9a96',surface:'#caa46e', wood:true})
  const ash = product('desk', 'white stained oak effect/black', 1000)
  expect(planColours(ash)).toMatchObject({frame:'#302f30',surface:'#e3d3b9'})
})

test('a new article can use an operator correction without changing its size or its neighbours', () => {
  const item = chair('future', 'Fog / New fabric')
  const correction = {frame:'#8C6430', surface:'#9696a1'}
  expect(planColours(item).source).toBe('unknown')
  const {container} = render(<ProductDetails product={{...item,plan_finish:correction}}/>)
  const drawing = container.querySelector('.rc-illustration')!
  expect(drawing.getAttribute('viewBox')).toBe('0 0 60 40')
  expect(drawing.querySelector('[stroke="#8C6430"]')).toBeInTheDocument()
  expect(drawing.querySelector('[fill="#9696a1"]')).toBeInTheDocument()
  expect(planColours(item).source).toBe('unknown')
  expect(planColours({...item, plan_finish:{...correction, frame:'url(https://example.test/)'}}).source).toBe('unknown')
})

test('the catalogue photo retains its own URL and falls back to the same drawing if it fails', () => {
  const item = {...chair('light','ash/Tallmyra white/black'), image_url:'https://example.test/light.jpg'}
  const {container, rerender} = render(<ProductRow product={item} choose={()=>{}}/>)
  const image = screen.getByRole('img')
  expect(image).toHaveAttribute('src',item.image_url)
  expect(image).toHaveAttribute('referrerpolicy','no-referrer')
  fireEvent.error(image)
  expect(container.querySelector('.rc-thumb [fill="#b4afa6"]')).toBeInTheDocument()
  rerender(<ProductRow product={{...item, image_url:'https://example.test/other.jpg'}} choose={()=>{}}/>)
  expect(screen.getByRole('img')).toHaveAttribute('src','https://example.test/other.jpg')
})

test('a failed or gated photo is labelled as an illustration without a photo credit', () => {
  const item = {...chair('light','ash/Tallmyra white/black'), photo_status:'rights_unconfirmed' as const,
    image_url:'https://example.test/light.jpg'}
  const {rerender} = render(<ProductDetails product={item}/>)
  expect(screen.getByText(/classroom use/)).toBeInTheDocument()
  fireEvent.error(screen.getByRole('img'))
  expect(screen.queryByText(/classroom use/)).toBeNull()
  expect(screen.getByText(/Photo unavailable/)).toBeInTheDocument()
  rerender(<ProductDetails product={{...item,image_url:null}}/>)
  expect(screen.getByText('Plan illustration')).toBeInTheDocument()
  expect(screen.queryByRole('img')).toBeNull()
})

test('the intake sheet flags a new ambiguous pair and escapes source text', () => {
  const make = (id: string, label: string) => ({
    ...chair(id, label), title: '<script>unsafe()</script>',
    compatible_variant_product_ids:['a','b'], source_hash:null,
  })
  const {html, report} = drawingSheet({products:[make('a','Mist'),make('b','Fog')], catalogue_snapshot:'sample'})
  expect(report).toMatchObject({flagged:2, same:1, pairs:1})
  expect(html).toContain('Missing exact photo')
  expect(html).toContain('Unknown finish')
  expect(html).not.toContain('<script>')
  expect(html).not.toContain('https://')
})

test('a new category is flagged even if its finish is known', () => {
  const piece = product('new-type','oak',1000)
  piece.facts.category = 'console'
  const {html, report} = drawingSheet({
    products:[{...piece, compatible_variant_product_ids:[], source_hash:'fixture'}], catalogue_snapshot:'sample',
  })
  expect(report.flagged).toBe(1)
  expect(html).toContain('Generic drawing for new category')
  expect(html).not.toContain('Unknown finish')
})

test('the published collection has a drawing for each article and distinct compatible finishes', () => {
  const path = '../data/catalogue/student-room-2026-12-17/'
  const catalogue: CatalogueFile = JSON.parse(readFileSync(path+'catalogue.json','utf8'))
  const media: CatalogueMedia = JSON.parse(readFileSync(path+'media.json','utf8'))
  const records = new Map(media.products.map(p => [p.product_id, p]))
  const products = catalogue.products.map(p => {
    const record = records.get(p.id)!
    const dimensions = (p.assembly ?? p).dimensions!
    // This dated fixture is in cm. The operator converts live source units in Python.
    expect([dimensions.width.unit, dimensions.depth.unit]).toEqual(['cm','cm'])
    const variants = media.variant_groups?.find(g => g.product_ids.includes(p.id))
    return {
      title:p.title, colour_label:record.colour_label ?? null, plan_finish:record.plan_finish?.colours,
      source_hash:record.photo?.source_hash ?? null, compatible_variant_product_ids:variants?.product_ids ?? [p.id],
      facts:{product_id:p.id, category:p.category!, width_cm:Math.ceil(+dimensions.width.value),
        depth_cm:Math.ceil(+dimensions.depth.value)},
    }
  })
  const {report, html} = drawingSheet({products, catalogue_snapshot:media.catalogue_snapshot})
  expect(report).toEqual({products:390, pairs:129, same:0, flagged:0, titleFallbacks:7, corrections:0, checkedCaptures:0})
  expect(html).not.toContain('https://')
  expect(html).not.toContain('<img')
})
