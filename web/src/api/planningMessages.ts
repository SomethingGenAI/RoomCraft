/**
 * Plain-language messages for planning, manual-check and intake outcomes (ROO-138).
 *
 * The API returns a `status` plus a `reason` that is often an internal code (`time_limit`,
 * `EmbeddingFailure:RATE_LIMIT`, `DOOR_SWING_BLOCKED`, ...). Each notice has two parts:
 * `text` says what happened, whether anything changed and what to try next; `details` keeps
 * the raw codes, HTTP status, backend detail and operator-facing cause, so a failure can still
 * be traced in the API logs. The web app shows `details` under "Technical details".
 * Codes are never personal data.
 */
import type { PlanResponse } from '../../../schema/ts/roomcraft'

type Status = PlanResponse['status']
export type PlanningStep = 'intake' | 'planning' | 'check'
/** `kept` applies only to the unchanged, checked plan after a separate edit failed. */
export type OutcomeContext = { edit?: boolean; manual?: boolean; kept?: boolean }
export type Notice = { text: string; details: string }

/** A planning request failed before a planning response arrived (HTTP or network). */
export class PlanningError extends Error {
  readonly details: string
  constructor(notice: Notice) {
    super(notice.text)
    this.name = 'PlanningError'
    this.details = notice.details
  }
}

const NOTHING_CHANGED = 'Your furniture hasn’t changed.'

/** What each status means, used when neither the reason nor verifier facts explain it. */
const STATUS_TEXT: Record<Status, string> = {
  verified: 'The plan passed every fit and budget check for the current inputs.',
  agent_incomplete: 'The planner stopped before it proposed a complete selection and layout, so nothing could be checked.',
  user_action_required: 'Planning needs a decision from you before it can continue.',
  agent_unavailable: 'The planner could not complete this request. No layout was verified.',
  spend_limit: 'This request reached its API cost limit, so planning stopped. Your furniture budget was not changed.',
  selection_rejected: 'The proposed furniture broke one of your requirements, so it was rejected before placement.',
  invalid_input: 'The request sent to the planner was inconsistent, so nothing was planned.',
  not_verified: 'No layout passed the fit and budget checks, so none is shown.',
  release_check_failed: 'A layout was found, but the final independent re-check did not pass, so it is not shown.',
}

const STATUS_HINT: Partial<Record<Status, string>> = {
  agent_incomplete: 'Try again.',
  agent_unavailable: 'Try again in a moment.',
  spend_limit: 'Try again later; a new request gets a fresh allowance.',
  invalid_input: 'Reload the page and try again.',
  not_verified: 'Try a larger budget, fewer pieces or smaller furniture.',
  release_check_failed: 'Generate again.',
}

/**
 * What the user reads when every check passed. The backend reason ("all checks passed") is a
 * log string; the verified panel shows the code-inserted total, delivery and facts.
 */
const VERIFIED_TEXT = {
  plan: 'Here’s your plan. Every piece fits your room and the total is within your budget.',
  edit: 'Done. Your updated plan still fits your room and stays within your budget.',
  cheaper: 'Done. I found a cheaper piece, and your plan still fits your room and stays within your budget.',
  manual: 'Your layout works. Everything fits and the total is within your budget.',
}

function verifiedText(reason: string, edit: boolean, manual: boolean): string {
  if (manual) return VERIFIED_TEXT.manual
  if (reason === 'Verified a cheaper replacement.') return VERIFIED_TEXT.cheaper
  return edit ? VERIFIED_TEXT.edit : VERIFIED_TEXT.plan
}

const MANUAL_FAILED = 'Your layout did not pass the fit and budget checks.'
const MANUAL_HINT = 'Move or rotate the piece and check again.'

const EDIT_TIMED_OUT = `The planner ran out of time before it could verify your edit. ${NOTHING_CHANGED} Try again.`

const isModelFailure = (reason: string) =>
  ['LLMRequestError', 'LLMUnavailableError', 'LLMConfigError'].includes(reason) || reason.startsWith('EmbeddingFailure:')

/**
 * ROO-135: a timed-out search leaves fit unknown, not infeasible. A model failure after the
 * timeout means no replacement could be suggested; both facts are kept.
 */
function timeoutText(response: PlanResponse, edit: boolean): string | null {
  const { status, reason } = response
  const searchTimedOut = response.explanation?.state === 'timeout'
  if (status === 'agent_incomplete' && reason === 'time_limit') {
    return edit ? EDIT_TIMED_OUT : 'The planner ran out of time before it could verify a plan. Try again.'
  }
  if (!searchTimedOut) return null
  if (status === 'not_verified') {
    return edit ? EDIT_TIMED_OUT
      : 'The layout search timed out before it could verify a plan, so it is still unknown whether this furniture fits. Try again.'
  }
  if (status === 'agent_unavailable' && isModelFailure(reason)) {
    return 'The layout search timed out, and the planner could not suggest a replacement. No new layout was verified. ' +
      (edit ? NOTHING_CHANGED + ' ' : '') + 'Try again.'
  }
  return null
}

/** Reasons the user can act on; shown in the notice text. */
const REASON_TEXT: Record<string, string> = {
  input_limit: 'The request was too large to send to the AI model. Remove some wishes in Ideas and try again.',
  // Spend limits.
  PLAN_API_SPEND_LIMIT: 'This request used up its API cost allowance before planning finished. Your furniture budget was not changed. Try again later.',
  EMBEDDING_SPEND_LIMIT: 'The style search used up its cost allowance. Try again later.',
  // Pins, owned furniture and feedback.
  pin_pass_conflict: 'A pinned piece is also marked Pass. Unpin it or remove the Pass vote.',
  unsupported_must_have: 'A must-have is not available in the catalogue. Remove or change it in Ideas.',
  pinned_product_unavailable: 'A pinned product is no longer available for delivery (sold out, price expired or not deliverable). Unpin it to continue.',
  pin_changed: 'A pinned piece was moved or changed. Pin it again or allow it to move.',
  previous_plan_other_room: 'The previous plan belongs to another room or room version. Generate a new plan for the current room.',
  pinned_item_not_placed: 'A pinned piece is not part of the previous verified layout. Unpin it and generate again.',
  pinned_owned_id_conflict: 'A pinned piece has the same ID as a piece of your own furniture. Reload the page and generate again.',
  invalid_owned_category_mapping: 'The category of a piece of your own furniture is not supported. Change it in Plan.',
  owned_item_not_retained: 'A piece of your own furniture is marked for replacement but still referenced. Review your furniture in Plan.',
  owned_access_sides_missing: 'Confirm the category and access sides of every retained piece of your own furniture in Plan.',
  owned_item_without_access_sides: 'Confirm the category and access sides of every retained piece of your own furniture in Plan.',
  duplicate_feedback: 'The same product was voted on twice. Reload furniture suggestions.',
  unknown_feedback_product: 'A Like or Pass vote refers to a product that is no longer in the catalogue. Reload furniture suggestions.',
  invalid_catalogue_feedback: 'Your Like or Pass votes do not match the current catalogue. Reload furniture suggestions.',
  // Selection and manual-check rejections.
  missing_must_have: 'A must-have piece is missing from the selection. Add it before checking.',
  passed_product_selected: 'The selection contains a product you marked Pass. Remove it or change your vote.',
  disliked_attribute_selected: 'The selection contains a product with a style or material you said you dislike.',
  product_unavailable: 'A selected product is not currently available for delivery. Choose another one.',
  duplicate_catalogue_product: 'The same catalogue product appears twice in the selection. Remove the duplicate.',
  manual_input_invalid: 'The manual layout could not be read. Undo the last change and try again.',
  manual_room_mismatch: 'The manual layout belongs to a different room version. Reload the plan.',
  manual_release_check_failed: 'The manual layout did not pass the final independent re-check.',
  // Release checks: the catalogue moved underneath the plan.
  catalogue_unavailable_before_release: 'A product in the plan became unavailable while it was being checked. Generate again.',
  catalogue_changed_before_release: 'The catalogue changed while the plan was being checked. Reload and generate again.',
  delivery_changed_before_release: 'Delivery prices changed while the plan was being checked. Generate again.',
}

/** Internal or operator-facing causes; kept under Technical details, the status text leads. */
const CAUSE_TEXT: Record<string, string> = {
  // Agent round stop reasons (api agent_loop.py).
  step_limit: 'the agent used all of its allowed model steps',
  no_tool_call: 'the model answered in text instead of calling a tool',
  incomplete: 'the model reply was cut off or malformed (for example the output token limit)',
  // Model client errors (class names, api llm_client.py).
  LLMUnavailableError: 'the model was unreachable, overloaded or timed out after the allowed retries',
  LLMRequestError: 'the model request was rejected (provider 4xx, or refused locally, e.g. input too large)',
  LLMConfigError: 'the language model is not configured correctly on the server (model ID, API key or cost settings)',
  planning_ledger_binding_unavailable: 'the request cost ledger could not be bound to the model client; no paid call was made',
}

/** Style-search embedding failures (api embedding_provider.py). */
const EMBEDDING_TEXT: Record<string, string> = {
  REQUEST_DEADLINE: 'it ran into the request’s time limit',
  DEADLINE: 'the embedding call timed out',
  RATE_LIMIT: 'the provider rate-limited the request (HTTP 429)',
  PROVIDER_UNAVAILABLE: 'the provider was unavailable (HTTP 5xx)',
  PROVIDER_ERROR: 'the provider returned an unexpected error',
  RETRIES_EXHAUSTED: 'every allowed retry failed',
  INVALID_RESPONSE: 'the provider returned an unusable embedding',
  AUTHENTICATION: 'the server’s API key was rejected (HTTP 401/403)',
  MISSING_CREDENTIAL: 'the server has no API key configured',
  CREDITS_EXHAUSTED: 'the provider account has no credits left (HTTP 402)',
  MODEL_UNAVAILABLE: 'the configured embedding model does not exist (HTTP 404)',
  MODEL_MISMATCH: 'the embedding model does not match the catalogue’s vectors',
  COST_CONFIGURATION: 'embedding prices are not configured on the server',
  REQUEST_LIMIT: 'the per-request embedding call limit was reached',
  INVALID_INPUT: 'the provider rejected the style text (HTTP 400)',
  EMPTY_QUERY: 'the style text was empty',
  QUERY_SIZE: 'the style text was too long',
}

const isCode = (reason: string) => /^[A-Za-z][\w:.-]*$/.test(reason)
const sentence = (text: string) => text.trim().replace(/([^.!?])$/, '$1.')

function causeText(reason: string): string | null {
  if (CAUSE_TEXT[reason]) return CAUSE_TEXT[reason]
  if (reason.startsWith('EmbeddingFailure:')) {
    const code = reason.slice('EmbeddingFailure:'.length)
    return `style search embedding failed: ${EMBEDDING_TEXT[code] ?? 'the provider returned an error'}`
  }
  return null
}

function codes(response: PlanResponse): string {
  const parts: string[] = [response.status]
  if (isCode(response.reason)) parts.push(response.reason)
  if (response.rejection_reason && response.rejection_reason !== response.reason) parts.push(response.rejection_reason)
  const ids = [...(response.rejection_categories ?? []), ...(response.rejection_ids ?? [])]
  if (ids.length) parts.push(ids.join(', '))
  return parts.join(' · ')
}

/** One notice for a planning or manual-check response. */
export function describePlanOutcome(response: PlanResponse, { edit = false, manual = false, kept = false }: OutcomeContext = {}): Notice {
  const { status, reason } = response
  if (status === 'verified') return { text: verifiedText(reason, edit, manual), details: '' }
  const parts: string[] = []
  const extra: string[] = []
  const unchanged = kept ? ' Your last verified plan is unchanged.' : ''
  const failure = kept && status === 'not_verified' ? 'The proposed edit did not pass the fit and budget checks.' : STATUS_TEXT[status]
  const cause = causeText(reason) ?? (response.rejection_reason ? causeText(response.rejection_reason) : null)
  if (cause) extra.push(cause)
  // Verifier facts are rendered by code from the check report (solver explanations.py).
  const facts = (status === 'not_verified' || status === 'invalid_input') && response.explanation?.state !== 'timeout'
    ? (response.explanation?.facts ?? []).map(fact => fact.text).filter(Boolean) : []
  if ((response.rejection_reason ?? reason) === 'budget_below_must_have_minimum') {
    const names = response.rejection_categories?.map(c => c.replaceAll('_',' ')) ?? []
    const needs = names.length ? 'Must-haves (' + names.join(', ') + ')' : 'Kept items'
    return {text: needs + ' exceed your furniture budget. Review your choices or budget.' + unchanged, details:codes(response)}
  }
  if (response.rejection_reason === 'unsupported_must_have' && response.rejection_categories?.length) {
    const categories = response.rejection_categories.map(c => c.replaceAll('_',' '))
    const text = categories.length === 1 ? 'A ' + categories[0] + ' is unavailable in this catalogue.' :
      'These items are unavailable in this catalogue — ' + categories.join(', ') + '.'
    return {text: text + unchanged, details:codes(response)}
  }
  const timedOut = timeoutText(response, edit)
  const known = REASON_TEXT[reason] ?? (response.rejection_reason ? REASON_TEXT[response.rejection_reason] : undefined)
  if (timedOut) {
    parts.push(timedOut)
    if (!isCode(reason)) extra.push(sentence(reason))
  } else if (facts.length) {
    parts.push(manual ? MANUAL_FAILED : failure, ...facts.map(sentence))
    if (!isCode(reason)) extra.push(sentence(reason))
    if (!manual && STATUS_HINT[status]) parts.push(STATUS_HINT[status]!)
  } else if (known) {
    if (status === 'spend_limit' || status === 'release_check_failed') parts.push(STATUS_TEXT[status])
    parts.push(known)
    if (response.rejection_categories?.length) parts.push(`Affected: ${response.rejection_categories.join(', ')}.`)
  } else {
    parts.push(manual && status === 'not_verified' ? MANUAL_FAILED : failure ?? `The planner returned an unknown status (${status}).`)
    // Solver and edit reasons that are already sentences stay visible.
    if (!isCode(reason)) parts.push(sentence(reason))
    if (response.rejection_categories?.length) parts.push(`Affected: ${response.rejection_categories.join(', ')}.`)
    const hint = manual && status === 'not_verified' ? MANUAL_HINT : STATUS_HINT[status]
    if (hint) parts.push(hint)
  }
  if (kept && !timedOut) parts.push(unchanged.trim())
  else if (edit && status !== 'user_action_required' && !parts.some(part => part.includes(NOTHING_CHANGED))) parts.push(NOTHING_CHANGED)
  return { text: parts.join(' '), details: [codes(response), ...extra].join(' · ') }
}

const STEP_LABEL: Record<PlanningStep, string> = {
  intake: 'reading wishes',
  planning: 'planning',
  check: 'layout check',
}

/** What the user reads for each HTTP status; the backend detail goes to details. */
function httpText(step: PlanningStep, status: number): string {
  switch (status) {
    case 401: case 403: return 'The classroom access password is missing or wrong. Unlock the app again.'
    case 409: return 'The catalogue changed. Reload the page.'
    case 413: return 'The request was too large. Remove some wishes in Ideas and try again.'
    case 422: return 'The request was rejected as invalid. Reload the page and try again.'
    case 429: return 'Too many requests. Wait a moment and try again.'
    case 503: return step === 'check' ? 'Layout checking is unavailable right now. Try again later.' : 'The assistant is unavailable right now. Try again later.'
    case 504: return 'The server took too long to answer. Try again.'
    default: return status >= 500 ? 'Something went wrong on the server. Try again in a moment.' : 'The request was refused. Reload the page and try again.'
  }
}

function detailText(detail: unknown): string | null {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length) {
    const first = detail[0] as { loc?: unknown[]; msg?: unknown }
    const where = Array.isArray(first?.loc) ? first.loc.join('.') : 'request'
    const more = detail.length > 1 ? ` (+${detail.length - 1} more)` : ''
    return `Invalid ${where}: ${String(first?.msg ?? 'invalid value')}${more}.`
  }
  return null
}

/** Notice for a non-2xx HTTP answer; `body` is the parsed JSON body, if there was one. */
export function describeHttpFailure(step: PlanningStep, status: number, body: unknown): Notice {
  const detail = body && typeof body === 'object' ? detailText((body as { detail?: unknown }).detail) : null
  return { text: httpText(step, status), details: `HTTP ${status} · ${STEP_LABEL[step]} · ${detail ?? 'no readable error detail'}` }
}

/** Notice when the server could not be reached at all (offline, DNS, CORS, connection reset). */
export function describeNetworkFailure(step: PlanningStep, error: unknown): Notice {
  const why = error instanceof Error && error.message ? error.message : 'unknown network error'
  return { text: 'The server could not be reached. Check your connection and try again.', details: `network · ${STEP_LABEL[step]} · ${why}` }
}
