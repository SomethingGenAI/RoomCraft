import { lazy, Suspense } from 'react'

const Studio = lazy(() => import('./Studio'))

export default function Pilot() {
  return <Suspense fallback={<p>Opening Studio…</p>}><Studio /></Suspense>
}
