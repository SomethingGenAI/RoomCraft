import { lazy, Suspense, useState } from 'react'
import { CourseFooter } from '../components/CourseFooter'
import { RoomCraftBrand } from '../components/RoomCraftBrand'
import { Palette } from './Palette'
import Welcome from '../pages/welcome/Welcome'

const Studio = lazy(() => import('./Studio'))

export default function Pilot() {
  const [started, setStarted] = useState(false)
  const [home, setHome] = useState(true)
  const [cool, setCool] = useState(false)

  // Keep the draft in memory when the user returns to the cover via the brand.
  return <>
    {home && <div className={cool ? 'rc-cover rc-cool' : 'rc-cover'}>
      <header className="top"><div className="top-inner">
        <RoomCraftBrand href="#welcome"/>
        <Palette cover cool={cool} setCool={setCool}/>
      </div></header>
      <main>
        <Welcome headingRef={null} action={started ? 'Continue my room' : 'Create my room'}
          onStart={() => { setStarted(true); setHome(false) }}/>
      </main>
      <CourseFooter/>
    </div>}
    {started && <div hidden={home}>
      <Suspense fallback={<p role="status">Opening Studio…</p>}>
        <Studio palette={{cool, setCool}} onHome={() => setHome(true)}/>
      </Suspense>
    </div>}
  </>
}
