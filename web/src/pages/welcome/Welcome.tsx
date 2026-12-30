import type { Ref } from 'react'

type WelcomeProps = {
  action?: string
  headingRef: Ref<HTMLHeadingElement>
  onStart: (useExample: boolean) => void
  onContinue?: () => void
}

export default function Welcome({ headingRef, onStart, onContinue, action = 'Create my room' }: WelcomeProps) {
  return (
    <section className="welcome" id="welcome">
      <div className="welcome-copy">
        <h1 ref={headingRef} tabIndex={-1}>Make room for the way you live.</h1>
        <p>Try the furniture you love in the room you have. See what fits before you buy.</p>
        <div className="welcome-actions">
          {onContinue && <button type="button" className="primary" onClick={onContinue}>Continue saved room</button>}
          <button type="button" className={onContinue ? 'secondary' : 'primary'} onClick={() => onStart(false)}>{action}</button>
        </div>
      </div>
      <img src="/make-room.webp" alt="Sunlit living room with a linen sofa and warm walnut furniture" />
    </section>
  )
}
