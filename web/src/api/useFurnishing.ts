import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import type { CatalogueView, IntakeRequest, ManualPlanDraft, OwnedItemInfo, Plan, PlanRequest, PlanResponse, ProductFeedback } from '../../../schema/ts/roomcraft'
import type { RoomDraft } from '../pages/plan/model/room'
import { budgetCents, MAX_WISHES, MAX_WISH_LENGTH, type WishesDraft } from '../pages/ideas/wishes'
import { matchesInput, measuredRoom, ownedWithPlanPositions, piecesFromPlan, type CataloguePiece } from '../pages/furnish/cataloguePreview'
import { chatPins } from '../pages/furnish/chatPins'
import { checkPlan, interpretWishes, planRoom } from './planning'
import { describePlanOutcome, PlanningError } from './planningMessages'

/** Technical details belong to the status message. */
type State = { pieces: CataloguePiece[]; pins: string[]; response: PlanResponse | null; ownedPositionPlan: Plan | null; pending: boolean; message: string; details?: string; inputKey: string }
export type Reply = { text: string; kind: 'assistant' | 'system'; details?: string }
const system = (text: string, details?: string): Reply => ({ text, kind: 'system', ...(details ? { details } : {}) })
const initial = (): State => ({ pieces: [], pins: [], response: null, ownedPositionPlan: null, pending: false, message: 'No furnishing plan has been verified.', inputKey: '' })

function matchesDraft(plan: Plan, candidate: ManualPlanDraft): boolean {
  return plan.items.length === candidate.items.length && candidate.items.every(item => plan.items.some(actual =>
    actual.id === item.id && (item.source === 'owned' ? actual.source === 'owned' && actual.owned_item_id === item.owned_item_id :
      actual.source === 'catalogue' && actual.product_id === item.product_id && !!actual.pinned === !!item.pinned))) &&
    plan.placements?.length === candidate.placements?.length &&
    !!candidate.placements?.every(position => plan.placements?.some(actual => matchesInput(actual, position)))
}

const REQUEST_REJECTED: PlanResponse['status'][] = ['user_action_required', 'selection_rejected']

/** The manual checker seam accepts a draft; only a backend verified response can release it. */
export type ManualPlanChange = (pieces: CataloguePiece[], pins: string[]) => void

export function useFurnishing(room: RoomDraft | null, wishes: WishesDraft, catalogue: CatalogueView | null, feedback: ProductFeedback[], preferenceRevision: number, selectedVariantIds: string[] = []) {
  const [state, setState] = useState<State>(initial)
  const current = useRef(state)
  const pending = useRef<AbortController | null>(null)
  const sequence = useRef(0)
  const [manualRevision, setManualRevision] = useState(0)
  const manualQueue = useRef<{ pieces: CataloguePiece[]; pins: string[]; before: Pick<State, 'pieces' | 'pins'> } | null>(null)
  const profileCache = useRef<{ key: string; sourceKey: string; profile: PlanRequest['profile']; wishes: PlanRequest['wishes'] } | null>(null)
  const historyKey = JSON.stringify([wishes.mustHave, wishes.messages])
  const profileKey = JSON.stringify([wishes.style, wishes.mustHave, wishes.messages])
  const lastVerified = useRef<{ response: PlanResponse; inputKey: string; request: PlanRequest } | null>(null)
  const identity = JSON.stringify([room, wishes.style, wishes.budget, wishes.mustHave, wishes.messages, catalogue?.catalogue_snapshot, preferenceRevision, feedback, selectedVariantIds])
  const latestIdentity = useRef(identity)
  useLayoutEffect(() => { latestIdentity.current = identity }, [identity])
  const update = (next: State) => {
    // A new message without its own details must not inherit the previous message's details.
    if (next.message !== current.current.message && next.details === current.current.details) next = { ...next, details: undefined }
    current.current = next; setState(next)
  }
  const released = state.inputKey === identity ? state.response : null

  useEffect(() => {
    pending.current?.abort(); ++sequence.current
    const next = { ...current.current, response: null, pending: false, message: 'Inputs changed. Generate a plan to verify this room.', details: undefined, inputKey: identity }
    current.current = next; setState(next)
    return () => { pending.current?.abort() }
  }, [identity])

  function reset() { pending.current?.abort(); ++sequence.current; lastVerified.current = null; manualQueue.current = null; profileCache.current = null; update(initial()) }
  function invalidate() { pending.current?.abort(); ++sequence.current; update({ ...current.current, response: null, pending: false, message: 'Unverified draft. Check the changed placement before relying on it.', inputKey: identity }) }
  function draft(pieces: CataloguePiece[], pins = current.current.pins) {
    pending.current?.abort(); ++sequence.current
    manualQueue.current = { pieces, pins, before: { pieces: current.current.pieces, pins: current.current.pins } }
    update({ ...current.current, pieces, pins, response: null, pending: true, message: 'Unverified draft. Checking this exact selection and placement…', inputKey: identity })
    setManualRevision(value => value + 1)
  }

  useEffect(() => {
    const queued = manualQueue.current
    if (!queued || !room || !catalogue) return
    const budget = budgetCents(wishes.budget)
    const retained = room.owned_items.filter(item => item.mode !== 'replace')
    const owned = Object.fromEntries(retained.flatMap(item => room.owned_item_info?.[item.id] ? [[item.id, room.owned_item_info[item.id]]] : []))
    const cached = profileCache.current?.key === profileKey ? profileCache.current : null
    let problem = !budget ? 'Enter a positive furniture budget in Ideas.' :
      room.openings.filter(opening => opening.kind === 'door').length !== 1 ? 'Choose one entrance door in Plan before checking.' :
        retained.some(item => !owned[item.id]?.category || !owned[item.id]?.access_sides?.length) ? 'Existing furniture details are missing. Planning is unavailable for this draft.' :
          (wishes.messages.length || profileCache.current?.sourceKey === historyKey) && !cached ? 'Use Let AI choose to interpret the current Ideas wishes before checking manual selections.' : ''
    const remembered = lastVerified.current?.response.plan
    const previous = remembered?.room_id === room.id && remembered.room_revision === room.revision ? remembered : null
    if (!previous && queued.before.pins.length) problem = 'Review pins after changing room measurements. Choose Allow moving before checking.'
    if (problem) { update({ ...current.current, response: null, pending: false, message: 'Unverified draft. ' + problem, inputKey: identity }); return }
    const controller = new AbortController(), version = ++sequence.current, key = identity
    pending.current?.abort(); pending.current = controller
    const explicitMustHaves = wishes.mustHave.map(category => category === 'shelf' ? 'shelving' : category === 'lamp' ? 'lighting' : category)
    const request: PlanRequest = { room: measuredRoom(room), profile: cached?.profile ?? { must_haves: explicitMustHaves as PlanRequest['profile']['must_haves'] },
      wishes: cached?.wishes ?? ['Manual selection using my Ideas must-haves.'], style: (wishes.style.toLowerCase().replaceAll(' ', '_') || 'no_preference') as PlanRequest['style'],
      budget_cents: budget!, destination: { postal_code: '80331' }, owned_items: owned as Record<string, OwnedItemInfo>, feedback,
      ...(previous ? { previous: { plan: previous, pinned_item_ids: queued.pins.filter(id => previous.items.some(item => item.id === id && item.source === 'catalogue')) } } : {}) }
    const candidate: ManualPlanDraft = { id: previous?.id ?? 'plan', room_id: room.id, room_revision: room.revision,
      items: [...retained.map(item => ({ id: item.id, source: 'owned' as const, owned_item_id: item.id })),
        ...queued.pieces.map((piece, index) => ({ id: piece.id, source: 'catalogue' as const, product_id: piece.product_id, priority: index + 1, pinned: queued.pins.includes(piece.id) }))],
      placements: [...ownedWithPlanPositions(room, previous).flatMap(item =>
        item.mode !== 'replace' && item.placement ? [{ item: item.id, ...item.placement }] : []),
        ...queued.pieces.flatMap(piece => piece.placement ? [{ item: piece.id, ...piece.placement }] : [])] }
    update({ ...current.current, response: null, pending: true, message: 'Unverified draft. Independent check in progress…', inputKey: key })
    const check = async () => {
      try {
        const response = await checkPlan({ request, candidate }, controller.signal)
        if (version !== sequence.current || latestIdentity.current !== key || controller.signal.aborted) return
        manualQueue.current = null
        const plan = response.plan
        if (response.status === 'verified' && plan && plan.verification?.passed && response.total_cents != null &&
          plan.room_id === room.id && plan.room_revision === room.revision && plan.budget_cents === budget &&
          plan.catalogue_snapshot === catalogue.catalogue_snapshot && matchesInput(response.verified_against, measuredRoom(room)) &&
          matchesDraft(plan, candidate)) {
          lastVerified.current = { response, inputKey: key, request }
          const retained = new Set(queued.pieces.filter(piece => piece.manuallyAdded).map(piece => piece.product_id))
          update({ ...current.current, pieces: piecesFromPlan(plan, retained), pins: queued.pins, response, ownedPositionPlan: plan, pending: false, message: describePlanOutcome(response, { manual: true }).text, inputKey: key })
        } else if (!lastVerified.current && response.status === 'selection_rejected' && response.rejection_reason === 'missing_must_have') {
          update({ ...current.current, pieces: queued.pieces, pins: queued.pins, response: null, pending: false, message: 'Unverified draft. Add the remaining must-have furniture before checking this draft.', inputKey: key })
        } else {
          const notice = response.status === 'verified' ? { text: 'The check response did not match this edit.', details: '' } : describePlanOutcome(response, { manual: true })
          update({ ...current.current, ...queued.before, response: null, pending: false, message: notice.text + ' Your last edit was not applied.', details: notice.details || undefined, inputKey: key })
        }
      } catch (error) {
        if (version !== sequence.current || latestIdentity.current !== key || controller.signal.aborted) return
        manualQueue.current = null
        update({ ...current.current, ...queued.before, response: null, pending: false, message: (error instanceof Error ? error.message : 'Manual check unavailable.') + ' Your last edit was not applied.', details: error instanceof PlanningError ? error.details : undefined, inputKey: key })
      }
    }
    void check()
    return () => { controller.abort() }
  // A manual action is checked after the current catalogue feedback/colour update renders.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [manualRevision, identity])

  async function generate(change?: string): Promise<Reply | null> {
    if (!room || !catalogue) return system('The real catalogue is unavailable. Browsing will return when it is loaded.')
    const budget = budgetCents(wishes.budget)
    if (!budget) return system('Enter a furniture budget greater than zero in Ideas.')
    const doors = room.openings.filter(opening => opening.kind === 'door')
    if (doors.length !== 1) return system('Choose a room with one entrance door in Plan before generating.')
    const kept = room.owned_items.filter(item => item.mode !== 'replace')
    const owned = Object.fromEntries(kept.flatMap(item => room.owned_item_info?.[item.id] ? [[item.id, room.owned_item_info[item.id]]] : []))
    if (kept.some(item => !owned[item.id]?.category || !owned[item.id]?.access_sides?.length)) return system('Existing furniture details are missing. Planning is unavailable for this draft.')
    const saved = lastVerified.current
    const remembered = saved?.response.plan
    const previous = remembered?.room_id === room.id && remembered.room_revision === room.revision ? remembered : null
    const currentPlan = saved?.inputKey === identity && !current.current.pending && previous &&
      matchesInput(current.current.pieces, piecesFromPlan(previous)) ? previous : null
    // The verified plan currently on screen; a failed edit may restore it because its inputs are unchanged.
    const shownVerified = currentPlan && saved && current.current.response === saved.response ? saved.response : null
    const pinEdit = change ? chatPins(change, currentPlan, room, catalogue.products, current.current.pins) : null
    if (pinEdit?.error) return system(pinEdit.error)
    manualQueue.current = null
    const pins = pinEdit?.pins ?? current.current.pins
    if (pinEdit) change = pinEdit.remaining || undefined
    const version = ++sequence.current, key = identity
    const controller = new AbortController()
    pending.current?.abort(); pending.current = controller
    if (!previous && current.current.pins.length) {
      const message = 'Room measurements changed. Review the pinned pieces and choose Allow moving before generating a new layout.'
      update({ ...current.current, pending: false, response: null, message, inputKey: identity })
      return system(message)
    }
    update({ ...current.current, response: null, pending: true, message: 'Planning and independent verification in progress…', inputKey: key })
    try {
      const retained = new Set(current.current.pieces.filter(piece => piece.manuallyAdded).map(piece => piece.product_id))
      let request: PlanRequest
      let response: PlanResponse
      let candidate: ManualPlanDraft | undefined
      let editedProfile: typeof profileCache.current = null
      if (pinEdit && !change && previous && saved) {
        request = { ...saved.request, previous: { plan: previous, pinned_item_ids: pins } }
        candidate = { id: previous.id, room_id: previous.room_id, room_revision: previous.room_revision,
          items: previous.items.map(item => item.source === 'owned' ? item :
            { id: item.id, source: item.source, product_id: item.product_id, priority: item.priority, pinned: pins.includes(item.id) }),
          placements: previous.placements }
        response = await checkPlan({ request, candidate }, controller.signal)
      } else {
        const history = profileCache.current?.sourceKey === historyKey ? profileCache.current : null
        const cached = history?.key === profileKey ? history : null
        const text = history ? [...history.wishes] : wishes.messages.map(message => message.text)
        if (!text.length) text.push(wishes.style ? 'Furnish this room in a ' + wishes.style + ' style.' : 'Furnish this room with my selected must-haves.')
        if (change) text.push(change)
        if (text.length > MAX_WISHES) throw new Error('Keep up to twenty wishes. Edit Ideas before adding another request.')
        const style = (wishes.style.toLowerCase().replaceAll(' ', '_') || 'no_preference') as PlanRequest['style']
        // The backend appends previous.change_request; do not send the latest edit twice.
        const planningWishes = previous && change ? text.slice(0, -1) : [...text]
        const preferredIds = [...new Set([...selectedVariantIds, ...current.current.pieces.map(piece => piece.product_id)])]
        if (preferredIds.length) {
          const preference = 'My current catalogue colour choices (exact product IDs): ' + preferredIds.join(', ')
          if (preference.length > MAX_WISH_LENGTH) throw new Error('Reduce the selected catalogue choices before generating.')
          planningWishes.push(preference)
        }
        if (planningWishes.length > MAX_WISHES) throw new Error('Keep room for colour choices within the twenty-wish limit. Edit Ideas before generating.')
        if (text.some(wish => !wish.trim() || wish.length > MAX_WISH_LENGTH)) throw new Error('Keep each wish within the Ideas text limit.')
        let profile = cached?.profile
        if (!cached || change) {
          const explicit = wishes.mustHave.map(category => category === 'shelf' ? 'shelving' : category === 'lamp' ? 'lighting' : category)
          // Keep established required pieces until the user edits the Ideas requirements.
          const mustHave = [...new Set([...explicit, ...(history?.profile.must_haves ?? [])])]
          const intake = await interpretWishes({ wishes: text as IntakeRequest['wishes'], style, must_have: mustHave as IntakeRequest['must_have'] }, controller.signal)
          if (version !== sequence.current || latestIdentity.current !== key || controller.signal.aborted) return null
          profile = intake.profile
        }
        if (!profile) throw new Error('Wish interpretation is unavailable.')
        const nextProfile = { key: profileKey, sourceKey: historyKey, profile, wishes: text as PlanRequest['wishes'] }
        const priorProfile = profileCache.current
        if (!previous || !change) profileCache.current = nextProfile
        request = { room: measuredRoom(room), profile, wishes: planningWishes as PlanRequest['wishes'], style,
          budget_cents: budget, destination: { postal_code: '80331' }, feedback, owned_items: owned as Record<string, OwnedItemInfo>,
          ...(!change && retained.size ? { retained_product_ids: [...retained] } : {}),
          ...(previous ? { previous: { plan: previous, pinned_item_ids: pins, change_request: change ?? null } } : {}) }
        response = await planRoom(request, controller.signal)
        if (previous && change) editedProfile = nextProfile
        // A chat request the backend rejected must not be replayed on later turns.
        else if (change && REQUEST_REJECTED.includes(response.status) && profileCache.current === nextProfile) profileCache.current = priorProfile
      }
      if (version !== sequence.current || latestIdentity.current !== key || controller.signal.aborted) return null
      if (response.status === 'verified') {
        if (!response.plan || !response.plan.verification?.passed || !response.verified_against ||
            response.plan.room_id !== room.id || response.plan.room_revision !== room.revision ||
            response.plan.budget_cents !== budget || response.plan.catalogue_snapshot !== catalogue.catalogue_snapshot ||
            !matchesInput(response.verified_against, measuredRoom(room)) || response.total_cents == null ||
            request.retained_product_ids?.some(id => !response.plan?.items.some(item => item.source === 'catalogue' && item.product_id === id))) {
          throw new Error('The plan response does not match the current inputs. Generate again.')
        }
        if (candidate && !matchesDraft(response.plan, candidate)) throw new Error('The check response did not match the requested pin change.')
        const verifiedPins = response.plan.items.filter(item => item.source === 'catalogue' && item.pinned).map(item => item.id)
        if (verifiedPins.length !== pins.length || pins.some(id => {
          const old = previous?.items.find(item => item.id === id)
          const item = response.plan?.items.find(item => item.id === id)
          const pose = previous?.placements?.find(position => position.item === id)
          return !verifiedPins.includes(id) || old?.source !== 'catalogue' || item?.source !== 'catalogue' ||
            old.product_id !== item.product_id || !pose || !response.plan?.placements?.some(position => matchesInput(position, pose))
        })) {
          throw new Error('The returned plan did not preserve the requested pins.')
        }
        if (editedProfile) profileCache.current = editedProfile
        lastVerified.current = { response, inputKey: key, request }
        const message = pinEdit ? 'Pin changes applied to the verified layout.' : describePlanOutcome(response, { edit: Boolean(request.previous) }).text
        update({ ...current.current, response, pieces: piecesFromPlan(response.plan, retained), pins: verifiedPins, ownedPositionPlan: response.plan, pending: false, message, inputKey: key })
        return { text: message, kind: 'assistant' }
      }
      const kept = shownVerified && lastVerified.current?.response === shownVerified ? shownVerified : null
      const ideas = wishes.mustHave.map(category => category === 'shelf' ? 'shelving' : category === 'lamp' ? 'lighting' : category) as string[]
      // Furniture chosen in Ideas is still required, so only a chat request may be described as skipped.
      const chat = Boolean(change) && !response.rejection_categories?.some(category => ideas.includes(category))
      const notice = describePlanOutcome(response, { edit: Boolean(request.previous), chat, kept: Boolean(kept) })
      const details = notice.details || undefined
      update({ ...current.current, response: kept, pending: false, message: notice.text, details, inputKey: key })
      return system(notice.text, details)
    } catch (error) {
      if (version !== sequence.current || latestIdentity.current !== key || controller.signal.aborted) return null
      const message = error instanceof Error ? error.message : 'Planning is unavailable. Please try again.'
      const details = error instanceof PlanningError ? error.details : undefined
      update({ ...current.current, response: null, pending: false, message, details, inputKey: key })
      return system(message, details)
    }
  }
  const ownedItems = room ? ownedWithPlanPositions(room, state.ownedPositionPlan) : []
  return { ...state, response: released, ownedItems, reset, draft, generate, invalidate }
}
export type FurnishingController = ReturnType<typeof useFurnishing>
