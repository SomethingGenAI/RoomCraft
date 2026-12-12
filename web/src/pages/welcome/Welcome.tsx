import type { Ref } from 'react'

type WelcomeProps = {
  headingRef: Ref<HTMLHeadingElement>
  onStart: (useExample: boolean) => void
}

/** The three steps a visitor goes through, in the app's own words. */
const steps = [
  ['Draw your room', 'Walls, doors, windows and the furniture you keep, in centimetres.'],
  ['Share your taste', 'Pick a style, write what you need and set a budget.'],
  ['Get a plan that fits', 'Real products, placed and checked against your room and budget.'],
] as const

export default function Welcome({ headingRef, onStart }: WelcomeProps) {
  return (
    <div className="welcome-page">
      <section className="welcome" id="welcome">
        <div className="welcome-copy">
          <p className="welcome-eyebrow">Room planning for students and first jobs in Munich</p>
          <h1 ref={headingRef} tabIndex={-1}>Make room for the way you live.</h1>
          <p>Try the furniture you love in the room you have. See what fits before you buy.</p>
          <div className="welcome-actions">
            <button type="button" className="primary" onClick={() => onStart(false)}>Create my room</button>
          </div>
        </div>
        <div className="welcome-image">
          <img src="/make-room.webp" alt="Sunlit living room with a linen sofa and warm walnut furniture" />
        </div>
      </section>
      <ol className="welcome-steps" aria-label="How it works">
        {steps.map(([title, text], index) => (
          <li key={title}>
            <span aria-hidden="true">{index + 1}</span>
            <div><strong>{title}</strong><p>{text}</p></div>
          </li>
        ))}
      </ol>
    </div>
  )
}
