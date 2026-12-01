import type { Ref } from 'react'

type WelcomeProps = {
  headingRef: Ref<HTMLHeadingElement>
  onStart: (useExample: boolean) => void
}

export default function Welcome({ headingRef, onStart }: WelcomeProps) {
  return (
    <section className="welcome" id="welcome">
      <div className="welcome-copy">
        <h1 ref={headingRef} tabIndex={-1}>Make room for the way you live.</h1>
        <p>Try the furniture you love in the room you have. See what fits before you buy.</p>
        <div className="welcome-actions">
          <button type="button" className="primary" onClick={() => onStart(false)}>Create my room</button>
          <button type="button" className="text-button" onClick={() => onStart(true)}>Try the 17 m² example</button>
        </div>
      </div>
      <img src="/make-room.webp" alt="Sunlit living room with a linen sofa and warm walnut furniture" />
    </section>
  )
}
