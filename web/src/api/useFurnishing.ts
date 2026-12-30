import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import type { CatalogueView, IntakeRequest, ManualPlanDraft, OwnedItemInfo, Plan, PlanDestination, PlanRequest, PlanResponse, ProductFeedback } from '../../../schema/ts/roomcraft'
import type { RoomDraft } from '../pages/plan/model/room'
import { budgetCents, intakeCategory, MAX_WISHES, MAX_WISH_LENGTH, type WishesDraft } from '../pages/ideas/wishes'
import { matchesInput, measuredRoom, ownedWithPlanPositions, piecesFromPlan, type CataloguePiece } from '../pages/furnish/cataloguePreview'
import { chatPins } from '../pages/furnish/chatPins'
import { matchesFulfilment } from './fulfilment'
import { checkPlan, interpretWishes, planRoom } from './planning'
import { describePlanOutcome, PlanningError } from './planningMessages'

/** Technical details belong to the status message. */
type State = {
  accepted?: { sourceKey: string; mustHave: PlanRequest['profile']['must_haves'] }
  checkedPreferences?: string
  styleTags?: string[]
  pieces: CataloguePiece[]
  pins: string[]
  response: PlanResponse | null
  ownedPositionPlan: Plan | null
  pending: boolean
  message: string
  details?: string
  inputKey: string
}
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

function verifiedFor(response: PlanResponse, request: PlanRequest, snapshot: string): response is PlanResponse & {plan: Plan} {
  const {plan, total_cents: total} = response
  return response.status === 'verified' && !!plan && !!plan.verification?.passed && !!plan.verification.context_hash &&
    !plan.verification.violations?.length && total != null && total <= request.budget_cents &&
    total === plan.verification.total_cents && plan.budget_cents === request.budget_cents &&
    plan.room_id === request.room.id && plan.room_revision === request.room.revision &&
    plan.catalogue_snapshot === snapshot && matchesInput(response.verified_against, request.room) &&
    matchesFulfilment(response, request.destination)
}

function pinsUnchanged(before: Plan | null, after: Plan, pins: string[]) {
  const marked = after.items.filter(i => i.source === 'catalogue' && i.pinned)
  return marked.length === pins.length && pins.every(id => {
    const old = before?.items.find(i => i.id === id)
    const next = after.items.find(i => i.id === id)
    const placed = before?.placements?.find(p => p.item === id)
    return old?.source === 'catalogue' && next?.source === 'catalogue' && next.pinned &&
      old.product_id === next.product_id && placed &&
      after.placements?.some(p => matchesInput(p, placed))
  })
}

type IntakeCache = { key: string; sourceKey: string; profile: PlanRequest['profile']; wishes: PlanRequest['wishes'] }
/** Device-local draft. Restoring it never restores a verified status. */
export type SavedFurnishing = { pieces: CataloguePiece[]; pins: string[]; plan: Plan | null; intake: IntakeCache | null }

/** The manual checker seam accepts a draft; only a backend verified response can release it. */
export type ManualPlanChange = (pieces: CataloguePiece[], pins: string[]) => void

export function useFurnishing(room: RoomDraft | null, wishes: WishesDraft, catalogue: CatalogueView | null, feedback: ProductFeedback[], preferenceRevision: number, selectedVariantIds: string[] = [], destination: PlanDestination = { postal_code: '80331' }, catalogueLoading = false) {
  const [state, setState] = useState<State>(initial)
  const current = useRef(state)
  const pending = useRef<AbortController | null>(null)
  const sequence = useRef(0)
  const [manualRevision, setManualRevision] = useState(0)
  const manualQueue = useRef<{ pieces: CataloguePiece[]; pins: string[]; before: Pick<State, 'pieces' | 'pins'>; applied?: () => void } | null>(null)
  const [profileCache, setProfileCache] = useState<IntakeCache | null>(null)
  const historyKey = JSON.stringify([wishes.mustHave, wishes.requirementsRevision, wishes.messages])
  const profileKey = JSON.stringify([wishes.style, historyKey])
  // The editor and the manual check must agree on when new words need intake.
  const needsInterpretation = (wishes.messages.length > 0 || profileCache?.sourceKey === historyKey)
    && profileCache?.key !== profileKey
  const lastVerified = useRef<{ response: PlanResponse; inputKey: string; request: PlanRequest } | null>(null)
  // Reopened from this device: supplies positions and pins, but no verified status.
  const restoredPlan = useRef<Plan | null>(null)
  const restoring = useRef(false)
  const preferences = JSON.stringify([profileKey, feedback, selectedVariantIds])
  const preferencesChanged = state.checkedPreferences !== undefined && state.checkedPreferences !== preferences
  // The catalogue agent must propose at least one purchase. When the only
  // request is a list of things already fixed in place, check that exact
  // layout instead. A name, unplaced item or free-text wish is never enough.
  const ownedLayout = !!room && !state.pieces.length && !state.pins.length && !profileCache &&
    !wishes.messages.length && !wishes.message.trim() && (!wishes.style || wishes.style === 'No preference') &&
    !feedback.length && !selectedVariantIds.length && wishes.mustHave.length > 0 &&
    room.owned_items.every(i => i.mode === 'fixed' && i.placement) &&
    wishes.mustHave.every(category => room.owned_items.some(i => room.owned_item_info?.[i.id]?.category === category))
  const identity = JSON.stringify([room, profileKey, wishes.budget, catalogue?.catalogue_snapshot, preferenceRevision, feedback, selectedVariantIds, destination])
  const latestIdentity = useRef(identity)
  const update = (next: State) => {
    // A new message without its own details must not inherit the previous message's details.
    if (next.message !== current.current.message && next.details === current.current.details) next = { ...next, details: undefined }
    current.current = next; setState(next)
  }
  const released = state.inputKey === identity ? state.response : null

  // Invalidate before the newly enabled controls can start a request. A passive
  // effect could cancel the first click after the catalogue finished loading.
  useLayoutEffect(() => {
    latestIdentity.current = identity
    pending.current?.abort(); ++sequence.current
    const next = { ...current.current, response: null, pending: false, message: 'Inputs changed. Generate a plan to verify this room.', details: undefined, inputKey: identity }
    current.current = next; setState(next)
    return () => { pending.current?.abort() }
  }, [identity])

  function reset() { pending.current?.abort(); ++sequence.current; lastVerified.current = null; restoredPlan.current = null; restoring.current = false; manualQueue.current = null; setProfileCache(null); update(initial()) }
  /** Reopen a saved draft and queue the same independent check as a manual edit. */
  function restore({ pieces, pins, plan, intake }: SavedFurnishing) {
    reset()
    restoredPlan.current = plan; setProfileCache(intake)
    if (pieces.length) { restoring.current = true; manualQueue.current = { pieces, pins, before: { pieces, pins } } }
    update({ ...initial(), pieces, pins, ownedPositionPlan: plan })
    setManualRevision(value => value + 1)
  }
  function invalidate(pieces = current.current.pieces) {
    pending.current?.abort()
    ++sequence.current
    update({ ...current.current, pieces, response: null, pending: false,
      message: 'Unverified draft. Check the changed placement before relying on it.', inputKey: identity })
  }
  function draft(pieces: CataloguePiece[], pins = current.current.pins, applied?: () => void) {
    pending.current?.abort(); ++sequence.current
    manualQueue.current = { pieces, pins, before: { pieces: current.current.pieces, pins: current.current.pins }, applied }
    update({ ...current.current, pieces, pins, response: null, pending: true, message: 'Unverified draft. Checking this exact selection and placement…', inputKey: identity })
    setManualRevision(value => value + 1)
  }

  useEffect(() => {
    const queued = manualQueue.current
    // Late recommendations change the inputs, so a reopened draft waits for them.
    if (queued && restoring.current && (!catalogue || catalogueLoading)) {
      update({ ...current.current, response: null, pending: false, message: 'Saved furniture opened as an unverified draft. It will be checked against the current catalogue.', inputKey: identity })
      return
    }
    if (!queued || !room || !catalogue) return
    const budget = budgetCents(wishes.budget)
    const retained = room.owned_items.filter(item => item.mode !== 'replace')
    const owned = Object.fromEntries(retained.flatMap(item => room.owned_item_info?.[item.id] ? [[item.id, room.owned_item_info[item.id]]] : []))
    const cached = profileCache?.key === profileKey ? profileCache : null
    let problem = !budget ? 'Enter a positive furniture budget in Ideas.' :
      room.openings.filter(opening => opening.kind === 'door').length > 1 ? 'Keep at most one door in Plan before checking.' :
        retained.some(item => !owned[item.id]?.category || !owned[item.id]?.access_sides?.length) ? 'Existing furniture details are missing. Planning is unavailable for this draft.' :
          needsInterpretation ? 'Use Let AI choose to apply your new preferences before checking manual edits.' : ''
    const remembered = lastVerified.current?.response.plan ?? restoredPlan.current
    const previous = remembered?.room_id === room.id && remembered.room_revision === room.revision ? remembered : null
    if (!previous && queued.pins.length) problem = 'Review pins after changing room measurements. Choose Allow moving before checking.'
    if (problem) {
      manualQueue.current = null
      // Keep an initial incomplete selection editable until the user completes
      // the brief. Only revert an edit when it replaced an accepted selection.
      update({ ...current.current, ...(lastVerified.current ? queued.before : {}),
        response: null, pending: false, message: 'Unverified draft. ' + problem, inputKey: identity })
      if (!lastVerified.current) queued.applied?.()
      return
    }
    const controller = new AbortController(), version = ++sequence.current, key = identity
    pending.current?.abort(); pending.current = controller
    const explicitMustHaves = wishes.mustHave.map(intakeCategory)
    const request: PlanRequest = { room: measuredRoom(room), profile: cached?.profile ?? { must_haves: explicitMustHaves as PlanRequest['profile']['must_haves'] },
      wishes: cached?.wishes ?? ['Manual selection using my Ideas must-haves.'], style: (wishes.style.toLowerCase().replaceAll(' ', '_') || 'no_preference') as PlanRequest['style'],
      budget_cents: budget!, destination, owned_items: owned as Record<string, OwnedItemInfo>, feedback,
      ...(previous ? { previous: { plan: previous, pinned_item_ids: queued.pins.filter(id => previous.items.some(item => item.id === id && item.source === 'catalogue')) } } : {}) }
    const candidate: ManualPlanDraft = { id: previous?.id ?? 'plan', room_id: room.id, room_revision: room.revision,
      items: [...retained.map(item => ({ id: item.id, source: 'owned' as const, owned_item_id: item.id })),
        ...queued.pieces.map((piece, index) => ({ id: piece.id, source: 'catalogue' as const, product_id: piece.product_id, priority: index + 1, pinned: queued.pins.includes(piece.id) }))],
      placements: [...ownedWithPlanPositions(room, previous).flatMap(item =>
        item.mode !== 'replace' && item.placement ? [{ item: item.id, ...item.placement }] : []),
        ...queued.pieces.flatMap(piece => piece.placement ? [{ item: piece.id, ...piece.placement }] : [])] }
    update({ ...current.current, response: null, pending: true, message: 'Unverified draft. Independent check in progress…', inputKey: key })
    // Until a reopened draft passes once there is no verified state to return to. Keep each
    // edit, so several outdated products can be removed one at a time.
    const unverified = restoring.current
    const fallback = unverified ? { pieces: queued.pieces, pins: queued.pins } : queued.before
    const consequence = unverified ? ' Your furniture is kept as an unverified draft.' : ' Your last edit was not applied.'
    const check = async () => {
      try {
        const response = await checkPlan({ request, candidate }, controller.signal)
        if (version !== sequence.current || latestIdentity.current !== key || controller.signal.aborted) return
        manualQueue.current = null
        if (verifiedFor(response, request, catalogue.catalogue_snapshot) && matchesDraft(response.plan, candidate)) {
          const plan = response.plan
          lastVerified.current = { response, inputKey: key, request }; restoring.current = false
          const retained = new Set(queued.pieces.filter(piece => piece.manuallyAdded).map(piece => piece.product_id))
          update({ ...current.current, pieces: piecesFromPlan(plan, retained), pins: queued.pins, response, ownedPositionPlan: plan, checkedPreferences: preferences, pending: false, message: describePlanOutcome(response, { manual: true }).text, inputKey: key })
          queued.applied?.()
        } else if (!lastVerified.current && response.status === 'selection_rejected' && response.rejection_reason === 'missing_must_have') {
          update({ ...current.current, pieces: queued.pieces, pins: queued.pins, response: null, pending: false, message: 'Unverified draft. Add the remaining must-have furniture before checking this draft.', inputKey: key })
          queued.applied?.()
        } else {
          const notice = response.status === 'verified' ? { text: 'The check response did not match this edit.', details: '' } : describePlanOutcome(response, { manual: true })
          update({ ...current.current, ...fallback, response: null, pending: false, message: notice.text + consequence, details: notice.details || undefined, inputKey: key })
          if (unverified) queued.applied?.()
        }
      } catch (error) {
        if (version !== sequence.current || latestIdentity.current !== key || controller.signal.aborted) return
        manualQueue.current = null
        update({ ...current.current, ...fallback, response: null, pending: false, message: (error instanceof Error ? error.message : 'Manual check unavailable.') + consequence, details: error instanceof PlanningError ? error.details : undefined, inputKey: key })
        if (unverified) queued.applied?.()
      }
    }
    void check()
    return () => { controller.abort() }
  // A manual action is checked after the current catalogue feedback/colour update renders.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [manualRevision, identity, catalogueLoading])

  async function generate(change?: string, mode: 'standard' | 'redesign' = 'standard'): Promise<Reply | null> {
    if (!room || !catalogue) return system('The real catalogue is unavailable. Browsing will return when it is loaded.')
    const budget = budgetCents(wishes.budget)
    if (!budget) return system('Enter a furniture budget greater than zero in Ideas.')
    const doors = room.openings.filter(opening => opening.kind === 'door')
    if (doors.length > 1) return system('Keep at most one door in Plan before generating.')
    const kept = room.owned_items.filter(item => item.mode !== 'replace')
    const owned = Object.fromEntries(kept.flatMap(item => room.owned_item_info?.[item.id] ? [[item.id, room.owned_item_info[item.id]]] : []))
    if (kept.some(item => !owned[item.id]?.category || !owned[item.id]?.access_sides?.length)) return system('Existing furniture details are missing. Planning is unavailable for this draft.')
    if (ownedLayout && !change && mode === 'standard') {
      draft([])
      return null
    }
    const saved = lastVerified.current
    const remembered = saved?.response.plan ?? restoredPlan.current
    // A failed *new* edit may leave an older plan in place only if it is
    // currently on screen with the very same measurements, choices and pins.
    const shown = saved?.inputKey === identity && !current.current.pending &&
      current.current.response === saved.response && remembered ? saved : null
    const pinEdit = change ? chatPins(change, shown?.response.plan ?? null, room, catalogue.products, current.current.pins) : null
    if (pinEdit?.error) return system(pinEdit.error)
    const pins = pinEdit?.pins ?? current.current.pins
    if (pinEdit) change = pinEdit.remaining || undefined
    manualQueue.current = null
    const version = ++sequence.current, key = identity
    const controller = new AbortController()
    pending.current?.abort(); pending.current = controller
    // Redesign keeps the certificate only when needed to enforce a pin.
    const fresh = mode === 'redesign'
    const previous = (!fresh || pins.length) && remembered?.room_id === room.id &&
      remembered.room_revision === room.revision ? remembered : null
    if (!previous && current.current.pins.length) {
      const message = 'Room measurements changed. Review the pinned pieces and choose Allow moving before generating a new layout.'
      update({ ...current.current, pending: false, response: null, message, inputKey: identity })
      return system(message)
    }
    update({ ...current.current, response: null, pending: true, message: 'Planning and independent verification in progress…', inputKey: key })
    try {
      if (pinEdit && !change && shown && previous) {
        // Pinning is an exact placement check, with no intake, model or layout search.
        const {retained_product_ids: _retained, ...prior} = shown.request
        const request: PlanRequest = {...prior, previous:{plan:previous,pinned_item_ids:pins}}
        const candidate: ManualPlanDraft = { id: previous.id, room_id: previous.room_id, room_revision: previous.room_revision,
          items: previous.items.map(item => item.source === 'owned' ? item :
            { id: item.id, source: item.source, product_id: item.product_id, priority: item.priority, pinned: pins.includes(item.id) }),
          placements: previous.placements }
        const response = await checkPlan({request,candidate}, controller.signal)
        if (version !== sequence.current || latestIdentity.current !== key || controller.signal.aborted) return null
        if (!verifiedFor(response,request,catalogue.catalogue_snapshot) || !matchesDraft(response.plan,candidate)) {
          throw new Error(response.status === 'verified' ? 'The check did not confirm the requested pins.' :
            describePlanOutcome(response,{manual:true}).text)
        }
        const message = 'Pin changes checked. Furniture stayed in place.'
        lastVerified.current = { response, inputKey:key, request }
        update({...current.current, response, pins, ownedPositionPlan:response.plan, pending:false, message, inputKey:key})
        return {text:message,kind:'assistant'}
      }
      const history = profileCache?.sourceKey === historyKey ? profileCache : null
      const cached = history?.key === profileKey ? history : null
      const text = history ? [...history.wishes] : wishes.messages.map(message => message.text)
      if (!text.length) {
        const brief = wishes.mustHave.length ? 'Furnish this room with my selected must-haves.' : 'Suggest furniture for this room.'
        text.push(wishes.style ? 'Furnish this room in a ' + wishes.style + ' style.' : brief)
      }
      const retrying = !previous && !!change && cached?.wishes.at(-1) === change
      if (change && !retrying) text.push(change)
      if (text.length > MAX_WISHES) throw new Error('Keep up to twenty wishes. Edit Ideas before adding another request.')
      const style = (wishes.style.toLowerCase().replaceAll(' ', '_') || 'no_preference') as PlanRequest['style']
      // The backend appends previous.change_request; do not send the latest edit twice.
      const planningWishes = previous && change ? text.slice(0, -1) : [...text]
      const existing = fresh ? [] : current.current.pieces
      const retained = new Set(existing.filter(piece => piece.manuallyAdded).map(piece => piece.product_id))
      const preferredIds = [...new Set([...selectedVariantIds, ...existing.map(piece => piece.product_id)])]
      if (preferredIds.length) {
        const preference = 'My current catalogue colour choices (exact product IDs): ' + preferredIds.join(', ')
        if (preference.length > MAX_WISH_LENGTH) throw new Error('Reduce the selected catalogue choices before generating.')
        planningWishes.push(preference)
      }
      if (planningWishes.length > MAX_WISHES) throw new Error('Keep room for colour choices within the twenty-wish limit. Edit Ideas before generating.')
      if (text.some(wish => !wish.trim() || wish.length > MAX_WISH_LENGTH)) throw new Error('Keep each wish within the Ideas text limit.')
      let profile = cached?.profile
      if (!cached || (change && !retrying)) {
        const explicit = wishes.mustHave.map(intakeCategory)
        // Keep established required pieces until the user edits the Ideas requirements.
        const mustHave = [...new Set([...explicit, ...(history?.profile.must_haves ?? [])])]
        const intake = await interpretWishes({ wishes: text as IntakeRequest['wishes'], style, must_have: mustHave as IntakeRequest['must_have'] }, controller.signal)
        if (version !== sequence.current || latestIdentity.current !== key || controller.signal.aborted) return null
        profile = intake.profile
      }
      if (!profile) throw new Error('Wish interpretation is unavailable.')
      const interpretation = { key: profileKey, sourceKey: historyKey, profile, wishes: text as PlanRequest['wishes'] }
      // Initial drafts can retry without paying for intake twice. A rejected edit
      // must not change the must-haves used to recheck the previously accepted room.
      if (!remembered) setProfileCache(interpretation)
      const request: PlanRequest = { room: measuredRoom(room), profile, wishes: planningWishes as PlanRequest['wishes'], style,
        budget_cents: budget, destination, feedback, owned_items: owned as Record<string, OwnedItemInfo>,
        ...(!change && retained.size ? { retained_product_ids: [...retained] } : {}),
        ...(previous ? { previous: { plan: previous, pinned_item_ids: pins, change_request: change ?? null } } : {}) }
      const response = await planRoom(request, controller.signal)
      if (version !== sequence.current || latestIdentity.current !== key || controller.signal.aborted) return null
      const rejected = ['user_action_required','selection_rejected','not_verified'].includes(response.status)
      // An abandoned chat proposal (including an edit timeout, #68) has
      // no effect on the exact plan still on screen. Never reuse a result
      // for a changed draft, a full redesign or an expired catalogue.
      const editTimeout = response.status === 'agent_incomplete' && response.reason === 'time_limit'
      const keep = shown && change && !fresh && (rejected || editTimeout) && !response.plan &&
        !/(unavailable|expired|refresh|stale)/i.test([response.reason, response.rejection_reason].join(' '))
        ? shown.response : null
      const notice = describePlanOutcome(response, { edit: Boolean(request.previous), kept: !!keep })
      const message = fresh && shown && response.status === 'agent_incomplete' && response.reason === 'time_limit'
        ? 'Redesign timed out. Recheck placement to review the unchanged room, or try Redesign again.'
        : notice.text
      const details = notice.details || undefined
      if (response.status === 'verified') {
        if (!verifiedFor(response, request, catalogue.catalogue_snapshot) ||
            request.retained_product_ids?.some(id => !response.plan?.items.some(item => item.source === 'catalogue' && item.product_id === id))) {
          throw new Error('The plan response does not match the current inputs. Generate again.')
        }
        if (!pinsUnchanged(previous, response.plan, pins)) {
          throw new Error('The plan does not match the requested pins. Check the original pieces and try again.')
        }
        setProfileCache(interpretation)
        lastVerified.current = { response, inputKey: key, request }; restoring.current = false
        update({ ...current.current, response, pins, checkedPreferences: preferences, styleTags: profile.style_tags,
          accepted: { sourceKey: historyKey, mustHave: profile.must_haves },
          pieces: piecesFromPlan(response.plan, retained), ownedPositionPlan: response.plan,
          pending: false, message, inputKey: key })
        return { text: message, kind: 'assistant' }
      }
      if (!remembered && rejected && change) setProfileCache(profileCache)
      update({ ...current.current, response: keep, pending:false, message, details, inputKey:key })
      return system(message, details)
    } catch (error) {
      if (version !== sequence.current || latestIdentity.current !== key || controller.signal.aborted) return null
      const message = error instanceof Error ? error.message : 'Planning is unavailable. Please try again.'
      const details = error instanceof PlanningError ? error.details : undefined
      update({ ...current.current, response: null, pending: false, message, details, inputKey: key })
      return system(message, details)
    }
  }
  const ownedItems = useMemo(() => room ? ownedWithPlanPositions(room, state.ownedPositionPlan) : [],
    [room, state.ownedPositionPlan])
  const required = state.accepted?.sourceKey === historyKey ? state.accepted.mustHave : undefined
  const saved = (): SavedFurnishing => ({ pieces: state.pieces, pins: state.pins, plan: state.ownedPositionPlan, intake: profileCache })
  return { ...state, saved, restore, required, needsInterpretation, preferencesChanged, response: released, ownedItems, ownedLayout, reset, draft, generate, invalidate }
}
export type FurnishingController = ReturnType<typeof useFurnishing>
