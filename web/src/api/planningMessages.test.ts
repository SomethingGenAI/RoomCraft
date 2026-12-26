/** ROO-138: every planning outcome reads as an explanation and keeps its codes in details. */
import { expect, test } from 'vitest'
import { describeHttpFailure, describeNetworkFailure, describePlanOutcome } from './planningMessages'
import type { PlanResponse } from '../../../schema/ts/roomcraft'

const outcome = (status: PlanResponse['status'], reason: string, extra: Partial<PlanResponse> = {}): PlanResponse => ({ status, reason, ...extra } as PlanResponse)
const statuses: PlanResponse['status'][] = ['agent_incomplete', 'user_action_required', 'agent_unavailable', 'spend_limit', 'selection_rejected', 'invalid_input', 'not_verified', 'release_check_failed']
const timeout = { state: 'timeout', message: 'Fit remains unknown.', facts: [] } as PlanResponse['explanation']

test.each(statuses)('%s with an unknown code still explains the status and keeps the codes in details', status => {
  const { text, details } = describePlanOutcome(outcome(status, 'some_new_code'))
  expect(text).toMatch(/[a-z].*\./)
  expect(text).not.toContain('some_new_code')
  expect(details).toBe(`${status} · some_new_code`)
})

test('a timed-out follow-up states the outcome without describing planner internals', () => {
  const { text, details } = describePlanOutcome(outcome('agent_incomplete', 'time_limit'), { edit: true })
  expect(text).toBe('The planner ran out of time before it could verify your edit. Your furniture hasn’t changed. Try again.')
  expect(details).toBe('agent_incomplete · time_limit')
})

test('a timed-out first plan does not talk about edits', () => {
  const { text } = describePlanOutcome(outcome('agent_incomplete', 'time_limit'))
  expect(text).toContain('planner ran out of time before it could verify a plan')
  expect(text).not.toContain('edit')
})

test.each(['step_limit', 'no_tool_call', 'incomplete'])('agent stop reason %s leads with the outcome and keeps the cause in details', reason => {
  const { text, details } = describePlanOutcome(outcome('agent_incomplete', reason))
  expect(text).toContain('planner stopped before it proposed a complete selection')
  expect(details.startsWith(`agent_incomplete · ${reason} · `)).toBe(true)
})

test('an input that is too large tells the user what to do', () => {
  expect(describePlanOutcome(outcome('agent_incomplete', 'input_limit')).text).toContain('Remove some wishes in Ideas')
})

test.each([
  ['LLMRequestError', 'request was rejected'],
  ['LLMUnavailableError', 'unreachable, overloaded or timed out'],
  ['LLMConfigError', 'not configured correctly'],
  ['EmbeddingFailure:RATE_LIMIT', 'rate-limited'],
  ['EmbeddingFailure:SOMETHING_NEW', 'returned an error'],
])('model failure %s shows a plain outcome and moves the cause to details', (reason, cause) => {
  const { text, details } = describePlanOutcome(outcome('agent_unavailable', reason))
  expect(text).toBe('The planner could not complete this request. No layout was verified. Try again in a moment.')
  expect(details).toContain(`agent_unavailable · ${reason} · `)
  expect(details).toContain(cause)
})

test('LLMRequestError is not described as an HTTP 4xx answer', () => {
  const { text, details } = describePlanOutcome(outcome('agent_unavailable', 'LLMRequestError'))
  expect(text + details).not.toMatch(/HTTP 4xx|Gemini refused/)
})

test('PR #73: a search timeout followed by a failed substitution keeps both facts', () => {
  const first = describePlanOutcome(outcome('agent_unavailable', 'LLMRequestError', { explanation: timeout }))
  expect(first.text).toMatch(/layout search timed out, and the planner could not suggest a replacement/)
  expect(first.text).not.toMatch(/Gemini|HTTP/)
  expect(first.details).toContain('agent_unavailable · LLMRequestError')
  const edit = describePlanOutcome(outcome('agent_unavailable', 'LLMRequestError', { explanation: timeout }), { edit: true })
  expect(edit.text).toMatch(/timed out.*could not suggest a replacement.*Your furniture hasn’t changed/)
})

test('user actions name the categories involved and keep IDs in details', () => {
  const pinned = describePlanOutcome(outcome('user_action_required', 'pinned_product_unavailable', { rejection_reason: 'pinned_product_unavailable', rejection_ids: ['ikea_1'] }))
  expect(pinned.text).toContain('Unpin it to continue')
  expect(pinned.details).toBe('user_action_required · pinned_product_unavailable · ikea_1')
  const unsupported = describePlanOutcome(outcome('user_action_required', 'unsupported_must_have', { rejection_categories: ['piano'] }))
  expect(unsupported.text).toContain('not available in the catalogue')
  expect(unsupported.text).toContain('Affected: piano.')
})

test('solver sentences stay visible, with a hint', () => {
  const { text, details } = describePlanOutcome(outcome('not_verified', 'Selection exceeds the trusted budget, including delivery.'))
  expect(text).toBe('No layout passed the fit, walkway and budget checks, so none is shown. Selection exceeds the trusted budget, including delivery. Try a larger budget, fewer pieces or smaller furniture.')
  expect(details).toBe('not_verified')
})

test('a layout search timeout says fit is unknown', () => {
  const { text, details } = describePlanOutcome(outcome('not_verified', 'Placement time budget exhausted.', { explanation: timeout }))
  expect(text).toContain('layout search timed out')
  expect(text).toContain('still unknown whether this furniture fits')
  expect(text).not.toContain('No layout passed')
  expect(details).toBe('not_verified · Placement time budget exhausted.')
})

const doorSwing = { state: 'rejected', message: 'This candidate failed verification.', facts: [
  { text: 'Furniture blocks the reserved door swing. Minimum axis-aligned separation for this conflict: 12 cm (rounded up).', code: 'DOOR_SWING_BLOCKED', items: ['bed'], value: 12, unit: 'cm' },
] } as PlanResponse['explanation']

test('a failed manual check shows the verifier’s facts instead of generic advice', () => {
  const { text, details } = describePlanOutcome(outcome('not_verified', 'DOOR_SWING_BLOCKED', { explanation: doorSwing }), { manual: true })
  expect(text).toBe('Your layout did not pass the fit, walkway and budget checks. Furniture blocks the reserved door swing. Minimum axis-aligned separation for this conflict: 12 cm (rounded up).')
  expect(text).not.toMatch(/budget,|smaller furniture/)
  expect(details).toBe('not_verified · DOOR_SWING_BLOCKED')
})

test('a failed manual check without facts falls back to manual advice', () => {
  const { text } = describePlanOutcome(outcome('not_verified', 'manual_check_incomplete'), { manual: true })
  expect(text).toBe('Your layout did not pass the fit, walkway and budget checks. Move or rotate the piece and check again.')
})

test('a generated plan with verifier facts shows them before the generic hint', () => {
  const overBudget = { state: 'infeasible', message: '', facts: [{ text: 'Over budget by €12.00.', code: 'OVER_BUDGET', items: [], value: 1200, unit: 'cents' }] } as PlanResponse['explanation']
  const { text } = describePlanOutcome(outcome('not_verified', 'No layout satisfies the constraints.', { explanation: overBudget }))
  expect(text).toBe('No layout passed the fit, walkway and budget checks, so none is shown. Over budget by €12.00. Try a larger budget, fewer pieces or smaller furniture.')
})

test('a sentence reason with a code-only rejection explains the rejection code', () => {
  const { text, details } = describePlanOutcome(outcome('selection_rejected', 'Agent selection omits a required furniture category', { rejection_reason: 'missing_must_have' }))
  expect(text).toContain('must-have piece is missing')
  expect(details).toBe('selection_rejected · missing_must_have')
})

test('a verified outcome reads as a user message, not the backend log string', () => {
  const plan = describePlanOutcome(outcome('verified', 'all checks passed'))
  expect(plan).toEqual({ text: 'Here’s your plan. Every piece fits your room, the walkways stay clear and the total is within your budget.', details: '' })
  expect(describePlanOutcome(outcome('verified', 'all checks passed'), { edit: true }).text).toMatch(/^Done\. Your updated plan still fits/)
  expect(describePlanOutcome(outcome('verified', 'Verified a cheaper replacement.'), { edit: true }).text).toMatch(/^Done\. I found a cheaper piece/)
  expect(describePlanOutcome(outcome('verified', 'all manual checks passed'), { manual: true }).text).toBe('Your layout works. Everything fits, the walkways stay clear and the total is within your budget.')
  for (const reason of ['all checks passed', 'all manual checks passed']) {
    expect(describePlanOutcome(outcome('verified', reason)).text).not.toContain('checks passed')
  }
})

test('a 503 shows one plain sentence and keeps the backend detail and status in details', () => {
  expect(describeHttpFailure('intake', 503, { detail: 'The language model is not configured.' })).toEqual({
    text: 'The assistant is unavailable right now. Try again later.',
    details: 'HTTP 503 · reading wishes · The language model is not configured.',
  })
  expect(describeHttpFailure('check', 503, null).text).toBe('Layout checking is unavailable right now. Try again later.')
})

test('other HTTP failures name what to do and keep the detail', () => {
  expect(describeHttpFailure('planning', 504, null)).toEqual({
    text: 'The server took too long to answer. Try again.',
    details: 'HTTP 504 · planning · no readable error detail',
  })
  expect(describeHttpFailure('check', 422, { detail: [{ loc: ['body', 'room', 'width_cm'], msg: 'too small' }, { loc: ['body'], msg: 'x' }] }).details)
    .toBe('HTTP 422 · layout check · Invalid body.room.width_cm: too small (+1 more).')
  expect(describeHttpFailure('planning', 401, null).text).toContain('access password')
})

test('network failures say the server was not reached', () => {
  expect(describeNetworkFailure('planning', new TypeError('Failed to fetch'))).toEqual({
    text: 'The server could not be reached. Check your connection and try again.',
    details: 'network · planning · Failed to fetch',
  })
})

test('a chat request for unavailable furniture says it was skipped', () => {
  const response = outcome('user_action_required', 'unsupported_must_have', { rejection_categories: ['wardrobe', 'side_table'] })
  expect(describePlanOutcome(response, { edit: true, chat: true, kept: true }).text).toBe('There’s no wardrobe or side table in the catalogue, so I didn’t add them. Your furniture hasn’t changed.')
  expect(describePlanOutcome(response, { chat: true }).text).toBe('There’s no wardrobe or side table in the catalogue, so I didn’t add them.')
  expect(describePlanOutcome(response, { edit: true }).text).toContain('Remove or change it in Ideas.')
})
