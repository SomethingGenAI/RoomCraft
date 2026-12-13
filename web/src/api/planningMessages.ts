/**
 * Plain-language messages for planning, manual-check and intake outcomes (ROO-138).
 *
 * The API returns a `status` plus a `reason` that is often an internal code (`time_limit`,
 * `EmbeddingFailure:RATE_LIMIT`, `pinned_product_unavailable`, ...). Each message says what
 * happened, whether anything changed and what to try next, and ends with the raw codes in
 * brackets so a failure can still be traced in the API logs. Codes are never personal data.
 */
import type { PlanResponse } from '../../../schema/ts/roomcraft'

type Status = PlanResponse['status']
export type PlanningStep = 'intake' | 'planning' | 'check'
export type OutcomeContext = { edit?: boolean }

const NOTHING_CHANGED = 'No changes were applied.'

/** What each status means, used when the reason alone does not explain it. */
const STATUS_TEXT: Record<Status, string> = {
  verified: 'The plan passed every fit, walkway and budget check for the current inputs.',
  agent_incomplete: 'The AI planner stopped before it had proposed a complete furniture selection and layout, so nothing could be checked.',
  user_action_required: 'Planning needs a decision from you before it can continue.',
  agent_unavailable: 'The planner could not complete this request: the AI service (Gemini) did not return a usable answer. No layout was verified, and this says nothing about whether your room can be furnished.',
  spend_limit: 'This request reached its API cost limit, so planning stopped. Your furniture budget was not changed.',
  selection_rejected: 'The proposed furniture broke one of your requirements, so code rejected it before placement.',
  invalid_input: 'The request sent to the planner was inconsistent, so nothing was planned.',
  not_verified: 'No layout passed the fit, walkway and budget checks, so none is shown.',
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

const EDIT_TIMED_OUT = `I ran out of time before I could verify that edit. ${NOTHING_CHANGED}`

function timeLimit(edit: boolean): string {
  return edit
    ? EDIT_TIMED_OUT + ' Follow-ups get a shorter time limit than a first plan, ' +
      'but adding or changing a piece reruns the whole planner: catalogue search, selection, layout and checks. ' +
      'Try again, or ask for one change at a time.'
    : 'The planner ran out of time before it could verify a plan: it had not finished choosing furniture, so no layout was checked. Try again.'
}

const isModelFailure = (reason: string) =>
  ['LLMRequestError', 'LLMUnavailableError', 'LLMConfigError'].includes(reason) || reason.startsWith('EmbeddingFailure:')

/**
 * ROO-135: when the layout search timed out, fit is unknown, not infeasible. Replaces the
 * status text for a timed-out search and for a failed substitution after one.
 */
function searchTimeoutText(status: Status, reason: string, edit: boolean): string | null {
  if (status === 'not_verified') {
    return edit ? EDIT_TIMED_OUT : 'The layout search timed out before it could verify a plan, so it is still unknown whether this furniture fits.'
  }
  if (status === 'agent_unavailable' && isModelFailure(reason)) {
    return 'The layout search timed out, and the planner could not suggest a replacement. No new layout was verified.'
  }
  return null
}

/** Reason codes from the agent loop, model clients and edit paths. */
const REASON_TEXT: Record<string, string | ((edit: boolean) => string)> = {
  // Agent round stop reasons (api agent_loop.py).
  time_limit: timeLimit,
  step_limit: 'The AI planner used all of its allowed model steps without proposing a complete selection and layout. Try again, or simplify the request.',
  no_tool_call: 'The AI planner answered in text instead of proposing furniture through its tools, so there was nothing to check. Try again.',
  incomplete: 'The AI planner’s reply was cut off or malformed, for example because it reached the output token limit. Try again.',
  input_limit: 'The request was too large to send to the AI model (input size limit). Remove some wishes in Ideas and try again.',
  // Model client errors (class names).
  LLMUnavailableError: 'Gemini was unreachable, overloaded or timed out after the allowed retries. Try again in a moment.',
  LLMRequestError: 'Gemini refused the request (HTTP 4xx), for example because the input was too large or an argument was invalid. Try again; if it repeats, check the API logs.',
  LLMConfigError: 'The language model is not configured correctly on the server (model ID, API key or cost settings). An operator needs to fix the configuration.',
  planning_ledger_binding_unavailable: 'The server could not attach this request’s API cost ledger to the model client, so it stopped before any paid call. This is a server configuration problem.',
  // Spend limits.
  PLAN_API_SPEND_LIMIT: 'This request used up its API cost allowance before planning finished. Your furniture budget was not changed. Try again later.',
  EMBEDDING_SPEND_LIMIT: 'The style search used up its embedding cost allowance. Try again later.',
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

/** Style-search embedding failures (api embedding_provider.py). */
const EMBEDDING_TEXT: Record<string, string> = {
  REQUEST_DEADLINE: 'it ran into the request’s time limit',
  DEADLINE: 'the embedding call timed out',
  RATE_LIMIT: 'Gemini rate-limited the request (HTTP 429)',
  PROVIDER_UNAVAILABLE: 'Gemini was unavailable (HTTP 5xx)',
  PROVIDER_ERROR: 'Gemini returned an unexpected error',
  RETRIES_EXHAUSTED: 'every allowed retry failed',
  INVALID_RESPONSE: 'Gemini returned an unusable embedding',
  AUTHENTICATION: 'the server’s Gemini key was rejected (HTTP 401/403)',
  MISSING_CREDENTIAL: 'the server has no Gemini key configured',
  CREDITS_EXHAUSTED: 'the Gemini account has no credits left (HTTP 402)',
  MODEL_UNAVAILABLE: 'the configured embedding model does not exist (HTTP 404)',
  MODEL_MISMATCH: 'the embedding model does not match the catalogue’s vectors',
  COST_CONFIGURATION: 'embedding prices are not configured on the server',
  REQUEST_LIMIT: 'the per-request embedding call limit was reached',
  INVALID_INPUT: 'Gemini rejected the style text (HTTP 400)',
  EMPTY_QUERY: 'the style text was empty',
  QUERY_SIZE: 'the style text was too long',
}

const isCode = (reason: string) => /^[A-Za-z][\w:.-]*$/.test(reason)

function reasonText(reason: string, edit: boolean): string | null {
  const known = REASON_TEXT[reason]
  if (typeof known === 'function') return known(edit)
  if (known) return known
  if (reason.startsWith('EmbeddingFailure:')) {
    const code = reason.slice('EmbeddingFailure:'.length)
    const what = EMBEDDING_TEXT[code] ?? 'Gemini returned an error'
    return `The style search could not embed your wishes with Gemini: ${what}. No furniture was chosen. Try again in a moment.`
  }
  return null
}

function codes(response: Pick<PlanResponse, 'status' | 'reason' | 'rejection_reason' | 'rejection_ids' | 'rejection_categories'>): string {
  const parts: string[] = [response.status]
  if (isCode(response.reason)) parts.push(response.reason)
  if (response.rejection_reason && response.rejection_reason !== response.reason) parts.push(response.rejection_reason)
  const ids = [...(response.rejection_categories ?? []), ...(response.rejection_ids ?? [])]
  if (ids.length) parts.push(ids.join(', '))
  return `[${parts.join(' · ')}]`
}

/**
 * One message for a planning or manual-check response. `edit` marks a follow-up on an
 * earlier verified plan, which has a shorter time limit.
 */
export function describePlanOutcome(response: PlanResponse, { edit = false }: OutcomeContext = {}): string {
  const { status, reason } = response
  if (status === 'verified') return reason
  const timedOut = response.explanation?.state === 'timeout' ? searchTimeoutText(status, reason, edit) : null
  const parts: string[] = []
  const specific = reasonText(reason, edit) ?? (response.rejection_reason ? reasonText(response.rejection_reason, edit) : null)
  if (specific) {
    if (timedOut) parts.push(timedOut)
    else if (status === 'spend_limit' || status === 'agent_unavailable' || status === 'release_check_failed') parts.push(STATUS_TEXT[status])
    parts.push(specific)
  } else {
    parts.push(timedOut ?? STATUS_TEXT[status] ?? `The planner returned an unknown status (${status}).`)
    // Solver and edit reasons are already sentences; show them as the detail.
    if (!isCode(reason)) parts.push(`Details: ${reason.trim().replace(/([^.!?])$/, '$1.')}`)
    if (response.rejection_categories?.length) parts.push(`Affected: ${response.rejection_categories.join(', ')}.`)
    const hint = timedOut && status === 'not_verified' ? 'Try again, or ask for fewer changes at once.' : STATUS_HINT[status]
    if (hint) parts.push(hint)
  }
  if (edit && status !== 'user_action_required' && !parts.some(part => part.includes(NOTHING_CHANGED))) parts.push(NOTHING_CHANGED)
  return `${parts.join(' ')} ${codes(response)}`
}

const STEP_LABEL: Record<PlanningStep, string> = {
  intake: 'Reading your wishes',
  planning: 'Planning',
  check: 'Checking your layout',
}

const HTTP_HINT: Record<number, string> = {
  401: 'The classroom access password is missing or wrong. Unlock the app again.',
  403: 'The classroom access password is missing or wrong. Unlock the app again.',
  409: 'The catalogue changed. Reload the page.',
  413: 'The request was too large for the server.',
  422: 'The server rejected the request as invalid. Reload the page; if it repeats, the web app and API versions may not match.',
  429: 'Too many requests. Wait a moment and try again.',
  500: 'The API crashed while handling the request. Check the API logs.',
  502: 'The AI service or a proxy failed. Try again in a moment.',
  503: 'The server is not configured for this, or a usage limit is reached.',
  504: 'The server took too long to answer (gateway or function timeout). Try again.',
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

/** Message for a non-2xx HTTP answer; `body` is the parsed JSON body, if there was one. */
export function describeHttpFailure(step: PlanningStep, status: number, body: unknown): string {
  const detail = body && typeof body === 'object' ? detailText((body as { detail?: unknown }).detail) : null
  const hint = HTTP_HINT[status] ?? (status >= 500 ? 'The server failed. Try again.' : 'The request was refused.')
  const what = detail ? `${detail.replace(/([^.!?])$/, '$1.')} ${detail === hint ? '' : hint}`.trim() : `${hint} The answer had no readable error detail.`
  return `${STEP_LABEL[step]} failed: ${what} [HTTP ${status} · ${step}]`
}

/** Message when the server could not be reached at all (offline, DNS, CORS, connection reset). */
export function describeNetworkFailure(step: PlanningStep, error: unknown): string {
  const why = error instanceof Error && error.message ? error.message : 'unknown network error'
  return `${STEP_LABEL[step]} failed: the server could not be reached. Check your connection and try again. [network · ${step} · ${why}]`
}
