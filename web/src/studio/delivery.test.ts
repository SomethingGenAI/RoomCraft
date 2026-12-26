import { expect, test } from 'vitest'
import type { PlanRequest } from '../../../schema/ts/roomcraft'
import { furnitureOnly, matchesFulfilment } from '../api/fulfilment'
import { product, roomFixture, verified } from '../api/planning.fixtures'
import { estimateDelivery } from './delivery'
import { canShop } from './shopping'

function order(...lines: [string,number][]) {
  const request = {room: roomFixture(), budget_cents: 75000} as PlanRequest
  const receipt = verified(request)
  const plan = receipt.plan!
  const item = plan.items[0]
  if (item.source !== 'catalogue') throw Error('Expected catalogue product')
  const template = receipt.shopping_list![0]
  const products = lines.map(([retailer_id,cents],i) =>
    ({...product('p'+i, 'White', cents), retailer_id}))
  plan.items = products.map(({facts}) => ({
    ...item, id: facts.product_id, product_id: facts.product_id,
    snapshot: {...item.snapshot, price_cents:facts.merchandise_cents, delivery_fee_cents:0},
  }))
  plan.placements = plan.items.map(({id},index) => ({item:id, x_cm:index*65, y_cm:100, rotation:0}))
  receipt.shopping_list = products.map(({facts}) => ({
    ...template, item_id:facts.product_id, product_id:facts.product_id,
    unit_price_cents:facts.merchandise_cents, product_url:facts.product_url,
  }))
  receipt.delivery_cents = 0
  receipt.total_cents = lines.reduce((sum,[,cents]) => sum+cents,0)
  plan.verification!.total_cents = receipt.total_cents
  plan.delivery = {...furnitureOnly, orders:[], product_subtotal_cents:receipt.total_cents}
  return {receipt,products}
}

test('the full furniture budget is spendable even when estimated delivery takes the total over', () => {
  const {receipt,products} = order(['ikea_de',64800],['ikea_de',9000],['ikea_de',1200])
  expect(canShop(receipt)).toBe(true)
  expect(estimateDelivery(receipt,products)).toMatchObject({
    total:84900, from:false, fees:[{name:'IKEA', cents:9900}],
  })
  expect(receipt.total_cents).toBe(75000)
  expect(receipt.delivery_cents).toBe(0)
  receipt.plan!.budget_cents = 74999
  expect(canShop(receipt)).toBe(false)
})

test('one estimate per retailer, computed from that store alone, including assembly parts', () => {
  const {receipt,products} = order(['ikea_de',35000],['ikea_de',5000],['jysk_de',10000],['jysk_de',15000])
  const part = receipt.shopping_list![0]
  receipt.shopping_list!.splice(0,1,
    {...part,product_id:'legs',unit_price_cents:2500,quantity:4},
    {...part,product_id:'top',unit_price_cents:25000})
  expect(estimateDelivery(receipt,products)).toMatchObject({
    from:true, total:78899, fees:[{name:'IKEA',cents:8900,from:false},{name:'JYSK',cents:4999,from:true}],
  })
})

test.each([[40000,8900],[40001,9900],[100000,9900],[100001,15900]])('IKEA freight band at %i cents', (subtotal,fee) => {
  const {receipt,products} = order(['ikea_de',subtotal])
  expect(estimateDelivery(receipt,products)?.total).toBe(subtotal+fee)
})

test('only JYSK shows one minimum and a missing retailer never defaults to IKEA', () => {
  const {receipt,products} = order(['jysk_de',1100],['jysk_de',9900])
  expect(estimateDelivery(receipt,products)).toMatchObject({
    total:15999, from:true, fees:[{name:'JYSK',cents:4999}],
  })
  expect(estimateDelivery(receipt,products.slice(1))).toBeNull()
  expect(estimateDelivery(receipt,[products[0],{...products[1],retailer_id:'unknown'}])).toBeNull()
})

test('a different pickup context or a stale delivery charge blocks the review', () => {
  const {receipt} = order(['ikea_de', 5000])
  expect(matchesFulfilment(receipt,{postal_code:'80331'})).toBe(false)
  const quote = receipt.plan!.delivery!
  quote.pickup_store_id = 'other'
  expect(canShop(receipt)).toBe(false)
  quote.pickup_store_id = furnitureOnly.pickup_store_id
  quote.product_subtotal_cents = 4000
  expect(canShop(receipt)).toBe(false)
  receipt.plan!.delivery = null
  expect(canShop(receipt)).toBe(false)
})
