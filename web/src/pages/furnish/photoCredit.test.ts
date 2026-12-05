import { expect, test } from 'vitest'
import { classroomPhotoCredit } from './products'

test('labels classroom photos whose rights are not confirmed, and nothing else', () => {
  const url = 'https://example.test/photo.jpg'
  expect(classroomPhotoCredit({ image_url: url, photo_status: 'rights_unconfirmed', retailer_id: 'ikea' }))
    .toBe('IKEA photo · classroom use, rights not confirmed')
  expect(classroomPhotoCredit({ image_url: url, photo_status: 'ready', retailer_id: 'ikea' })).toBeNull()
  expect(classroomPhotoCredit({ image_url: null, photo_status: 'rights_unconfirmed', retailer_id: 'ikea' })).toBeNull()
})
