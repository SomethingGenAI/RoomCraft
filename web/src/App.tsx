import { useEffect, useRef, useState } from 'react'
import Welcome from './pages/welcome/Welcome'
import PlanPage from './pages/plan/PlanPage'
import PhotosPage from './pages/photos/PhotosPage'
import PicksPage from './pages/picks/PicksPage'
import FurnishPage from './pages/furnish/FurnishPage'
import { previewRoom } from './pages/furnish/cataloguePreview'
import { furnishDraftIssue } from './pages/furnish/draftRules'
import { useFurnishing } from './api/useFurnishing'
import ReviewPage from './pages/review/ReviewPage'
import { useCataloguePicks } from './api/useCataloguePicks'
import IdeasPage from './pages/ideas/IdeasPage'
import { budgetCents, emptyWishes } from './pages/ideas/wishes'
import { createRoom } from './pages/plan/model/sample'
import type { RoomDraft } from './pages/plan/model/room'
import { ConfirmDialog } from './components/ConfirmDialog'
import { useSavedRoom } from './storage/useSavedRoom'
import { roomIssue } from './pages/plan/model/validation'

const steps = [
  { label: 'Plan', title: 'Create your room', description: 'Set your room dimensions and add doors, windows and fixed obstacles.', next: 'Continue to photos' },
  { label: 'Photos', title: 'Add room photos', description: 'Choose photos that show a stretch of floor. You can check the preview as you go.', next: 'Continue to ideas' },
  { label: 'Ideas', title: 'Describe your ideal room', description: 'Choose a look, tell us what you need and set a budget.', next: 'See furniture picks' },
  { label: 'Picks', title: 'Two furniture picks', description: 'Tell us what you like, or go straight to furnishing.', next: 'Start furnishing' },
  { label: 'Furnish', title: 'Furnish your room', description: 'Arrange your existing furniture and explore your room in 2D.', next: 'Review my room' },
  { label: 'Review', title: 'My room', description: 'Your ideas, brought together in one plan.', next: '' },
]

export default function App() {
  const [step, setStep] = useState(-1) // -1 is the welcome page.
  const [furthestStep, setFurthestStep] = useState(0)
  const [useExample, setUseExample] = useState(false)
  const [room, setRoom] = useState<RoomDraft | null>(null)
  const [photos, setPhotos] = useState<File[]>([])
  const [wishes, setWishes] = useState(emptyWishes)
  const catalogue = useCataloguePicks(wishes, step >= 3)
  const picks = catalogue.picks
  const furnishing = useFurnishing(room, wishes, catalogue.catalogue, catalogue.feedback, catalogue.preferenceRevision, picks.map(pick => pick.variantId), catalogue.loading)
  const [pendingStart, setPendingStart] = useState<boolean | null>(null)
  const [reset, setReset] = useState(false)
  const [saveDialog, setSaveDialog] = useState<'save' | 'delete' | null>(null)
  const [lastStep, setLastStep] = useState(0) // The welcome page is not a place to resume.
  const [editorSession, setEditorSession] = useState(0)
  const [measurementsValid, setMeasurementsValid] = useState(true)
  const savedRoom = useSavedRoom(room && { room, wishes, furnishing: furnishing.saved(), step: lastStep, furthestStep })
  const heading = useRef<HTMLHeadingElement>(null)
  const [stageActions, setStageActions] = useState<HTMLDivElement | null>(null)
  const current = steps[step]
  const roomError = !measurementsValid ? 'Correct the room measurements.' : room ? roomIssue(room) : 'Create a room first.'
  const furnishedRoom = room ? previewRoom(room, furnishing.pieces, catalogue.catalogue?.products ?? [], furnishing.response?.plan, catalogue.catalogue?.catalogue_snapshot) : null
  const furnishError = furnishedRoom ? furnishDraftIssue(furnishedRoom) : ''
  const wishesError = budgetCents(wishes.budget) === null

  useEffect(() => {
    heading.current?.focus()
  }, [step])

  /** Keep visited steps available and let the heading announce each page. */
  function goToStep(index: number) {
    if (index > 0 && roomError) return
    if (index > 2 && wishesError) return
    if (index === 5 && furnishError) return
    setStep(index)
    if (index >= 0) setLastStep(index)
    setFurthestStep(previous => Math.max(previous, index))
  }

  /** Preserve an existing draft; confirm before replacing furniture or photos. */
  function startRoom(example: boolean) {
    if (room && example !== useExample && (room.owned_items.length || furnishing.pieces.length || photos.length)) { setPendingStart(example); return }
    openRoom(example)
  }

  function openRoom(example: boolean) {
    setPendingStart(null)
    if (!room || example !== useExample) {
      setRoom(createRoom(example))
      setPhotos([])
      catalogue.reset()
      furnishing.reset()
      setFurthestStep(0)
      setEditorSession(previous => previous + 1)
      setMeasurementsValid(true)
    }
    setUseExample(example)
    goToStep(0)
  }

  /** A reopened plan is unverified until the current catalogue check passes. */
  function continueSavedRoom() {
    if (room) { goToStep(lastStep); return }
    const saved = savedRoom.resume()
    if (!saved) return
    // Review needs a fresh check first, and invalid inputs reopen where they can be fixed.
    const limit = roomIssue(saved.room) ? 0 : budgetCents(saved.wishes.budget) === null ? 2 : 4
    const target = Math.min(saved.step, limit)
    setRoom(saved.room)
    setUseExample(saved.room.id === 'sample_room')
    setWishes(saved.wishes)
    furnishing.restore(saved.furnishing)
    setEditorSession(previous => previous + 1)
    setFurthestStep(Math.max(saved.furthestStep, target))
    setStep(target); setLastStep(target)
  }

  function resetRoom() {
    setRoom(createRoom(true))
    setPhotos([])
    catalogue.reset()
    furnishing.reset()
    setUseExample(true)
    setEditorSession(previous => previous + 1)
    setReset(false)
    setMeasurementsValid(true)
  }

  function changeMeasuredRoom(next: RoomDraft) {
    const dx = (next.origin_offset?.x_cm ?? 0) - (room?.origin_offset?.x_cm ?? 0)
    const dy = (next.origin_offset?.y_cm ?? 0) - (room?.origin_offset?.y_cm ?? 0)
    if (dx || dy) furnishing.draft(furnishing.pieces.map(item => ({ ...item, placement: item.placement ? { ...item.placement, x_cm: item.placement.x_cm - dx, y_cm: item.placement.y_cm - dy } : item.placement })), furnishing.pins)
    setRoom(next); setUseExample(next.id === 'sample_room')
  }

  return (
    <>
      <header className="top">
        <div className="top-inner">
          <a className="brand" href="#welcome" onClick={event => {
            event.preventDefault()
            goToStep(-1)
          }}>
            <span className="brand-mark" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <rect x="3" y="3" width="18" height="18" rx="1" />
                <path d="M10 3v18m0-10h11m-5 0v5" />
              </svg>
            </span>
            RoomCraft
          </a>
          <div className="save-controls">
            <span aria-live="polite">{savedRoom.error || (savedRoom.saving ? 'Saved on this device' : '')}</span>
            {step >= 0 && !savedRoom.saving && <button type="button" className="save-button" onClick={() => setSaveDialog('save')}>
              <svg aria-hidden="true" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 4v11m-5-5 5 5 5-5M5 20h14" /></svg>
              Save on this device
            </button>}
            {savedRoom.exists && <button type="button" className="text-button" onClick={() => setSaveDialog('delete')}>Delete saved room</button>}
          </div>
        </div>
      </header>
      <main>
        {step === -1 ? (
          <Welcome headingRef={heading} onStart={startRoom} onContinue={savedRoom.exists && (!room || savedRoom.saving) ? continueSavedRoom : undefined} />
        ) : (
          <>
            <nav className="steps" aria-label="Planning steps">
              {steps.map(({ label }, index) => (
                <button key={label} type="button" disabled={index > furthestStep || (index > 0 && !!roomError) || (index > 2 && wishesError) || (index === 5 && !!furnishError)}
                  aria-current={index === step ? 'step' : undefined} onClick={() => goToStep(index)}>
                  <span>{index + 1}</span> {label}
                </button>
              ))}
            </nav>
            <header className="stage-header">
              <div>
                <h1 ref={heading} tabIndex={-1}>{current.title}</h1>
                <p>{current.description}</p>
              </div>
              <div className="stage-actions" ref={setStageActions}>
                <button type="button" className="secondary" onClick={() => step === 0 ? setReset(true) : goToStep(step - 1)}>{step === 0 ? 'Reset' : 'Back'}</button>
                {current.next && (
                  <button type="button" className="primary" disabled={!!roomError || (step === 2 && wishesError) || (step === 4 && !!furnishError)}
                    title={roomError ? 'Fix room errors before continuing.' : step === 4 && furnishError ? 'Fix furnishing errors before continuing.' : step === 2 && wishesError ? 'Enter a valid furniture budget to continue.' : undefined}
                    onClick={() => goToStep(step + 1)}>{current.next}</button>
                )}
              </div>
            </header>
            {room && <div hidden={step !== 0}>
              <PlanPage key={editorSession} room={room} onChange={changeMeasuredRoom} onValidityChange={setMeasurementsValid}
                onReplaceRoom={() => { furnishing.reset(); setEditorSession(previous => previous + 1) }} />
            </div>}
            {room && furthestStep >= 4 && <div hidden={step !== 4}>
              <FurnishPage key={`furnish-${editorSession}`} room={room} onChange={setRoom} picks={picks} photos={photos} catalogue={catalogue.catalogue} controller={furnishing} onColourChoice={catalogue.selectVariant} loading={catalogue.loading} error={catalogue.error} />
            </div>}
            {step === 0 || step === 4 ? null : step === 1 ? (
              <PhotosPage files={photos} onChange={setPhotos} onSkip={() => goToStep(2)} />
            ) : step === 2 ? (
              <IdeasPage wishes={wishes} onChange={setWishes} />
            ) : step === 3 ? (
              <PicksPage picks={picks} onChange={catalogue.change} loading={catalogue.loading} error={catalogue.error} onRetry={catalogue.retry} />
            ) : step === 5 && room ? (
              <ReviewPage room={room} plan={furnishing.response?.status === 'verified' ? furnishing.response.plan ?? null : null} photos={photos} budgetCents={budgetCents(wishes.budget) ?? 0} actionsContainer={stageActions} onBack={() => goToStep(4)} />
            ) : <section className="step-placeholder" aria-label={`${current.label} preview`}>
              <p>{useExample ? '17 m² example selected.' : 'Empty room selected.'}</p>
              <p>{current.label} is not available yet. You can explore the steps with Back and Continue.</p>
              <p>{furnishing.response?.status === 'verified' ? 'A plan is verified for the current inputs. Return to Furnish for its measurements and shopping list.' : 'No furnishing plan has been verified.'}</p>
            </section>}
          </>
        )}
      </main>
      {pendingStart !== null && <ConfirmDialog title="Start a new room?" description="This replaces your current room and its furniture, and removes all added photos." action="Replace room" onConfirm={() => openRoom(pendingStart)} onCancel={() => setPendingStart(null)} />}
      {reset && <ConfirmDialog title="Reset to the 17 m² example?" description="This replaces your current room and its furniture, and removes all added photos." action="Reset room" onConfirm={resetRoom} onCancel={() => setReset(false)} />}
      {saveDialog === 'save' && <ConfirmDialog title="Save this room on this device?" action="Save room" destructive={false}
        description={'Your room, furniture, wishes and budget will be stored in this browser and updated as you work, until you delete them. Photos are not saved. Anyone using this browser can open the room.' + (savedRoom.exists ? ' This replaces the room already saved here.' : '')}
        onConfirm={() => { savedRoom.start(); setSaveDialog(null) }} onCancel={() => setSaveDialog(null)} />}
      {saveDialog === 'delete' && <ConfirmDialog title="Delete the saved room?" action="Delete saved room"
        description={'This removes the saved room, furniture, wishes and budget from this browser.' + (room ? ' The room you have open stays until you close or reload the page.' : '')}
        onConfirm={() => { savedRoom.remove(); setSaveDialog(null) }} onCancel={() => setSaveDialog(null)} />}
      <footer className="site-footer">
        <div className="footer-inner">
          <p><strong>RoomCraft</strong><span>Group 15 · Course project</span></p>
          <p>Foundations and Application of Generative AI<span>(CITHN2014)</span></p>
          <address>Arcisstraße 21<br />80333 München-Maxvorstadt</address>
        </div>
      </footer>
    </>
  )
}
