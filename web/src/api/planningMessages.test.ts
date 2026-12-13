/** ROO-138: every planning outcome reads as an explanation and keeps its codes. */
import { expect, test } from 'vitest'
import { describeHttpFailure, describeNetworkFailure, describePlanOutcome } from './planningMessages'
import type { PlanResponse } from '../../../schema/ts/roomcraft'

const outcome = (status: PlanResponse['status'], reason: string, extra: Partial<PlanResponse> = {}): PlanResponse => ({ status, reason, ...extra } as PlanResponse)
const statuses: PlanResponse['status'][] = ['agent_incomplete', 'user_action_required', 'agent_unavailable', 'spend_limit', 'selection_rejected', 'invalid_input', 'not_verified', 'release_check_failed']

test.each(statuses)('%s with an unknown code still explains the status and keeps the codes', status => {
  const message = describePlanOutcome(outcome(status, 'some_new_code'))
  expect(message).toMatch(/[a-z].*\. /)
  expect(message.endsWith(`[${status} · some_new_code]`)).toBe(true)
  expect(message).not.toBe('some_new_code')
})

test('a timed-out follow-up explains the shorter edit limit and that nothing changed', () => {
  const message = describePlanOutcome(outcome('agent_incomplete', 'time_limit'), { edit: true })
  expect(message).toContain('Follow-ups get a shorter time limit')
  expect(message).toContain('reruns the whole planner')
  expect(message).toMatch(/^I ran out of time before I could verify that edit\./)
  expect(message.match(/No changes were applied\./g)).toHaveLength(1)
  expect(message.endsWith('[agent_incomplete · time_limit]')).toBe(true)
})

test('a timed-out first plan does not talk about follow-ups', () => {
  const message = describePlanOutcome(outcome('agent_incomplete', 'time_limit'))
  expect(message).toContain('planner ran out of time before it could verify a plan')
  expect(message).not.toContain('Follow-up')
})

test.each([
  ['step_limit', 'allowed model steps'],
  ['no_tool_call', 'answered in text'],
  ['incomplete', 'output token limit'],
  ['input_limit', 'too large'],
])('agent stop reason %s is explained', (reason, text) => {
  expect(describePlanOutcome(outcome('agent_incomplete', reason))).toContain(text)
})

test.each([
  ['LLMRequestError', 'Gemini refused the request'],
  ['LLMUnavailableError', 'unreachable, overloaded or timed out'],
  ['LLMConfigError', 'not configured correctly'],
  ['EmbeddingFailure:RATE_LIMIT', 'rate-limited'],
  ['EmbeddingFailure:SOMETHING_NEW', 'Gemini returned an error'],
])('model failure %s names the cause and keeps the code', (reason, text) => {
  const message = describePlanOutcome(outcome('agent_unavailable', reason))
  expect(message).toContain('did not return a usable answer')
  expect(message).toContain(text)
  expect(message.endsWith(`[agent_unavailable · ${reason}]`)).toBe(true)
})

test('user actions name the product IDs and categories involved', () => {
  const pinned = describePlanOutcome(outcome('user_action_required', 'pinned_product_unavailable', { rejection_reason: 'pinned_product_unavailable', rejection_ids: ['ikea_1'] }))
  expect(pinned).toContain('Unpin it to continue')
  expect(pinned.endsWith('[user_action_required · pinned_product_unavailable · ikea_1]')).toBe(true)
  const unsupported = describePlanOutcome(outcome('user_action_required', 'unsupported_must_have', { rejection_categories: ['piano'] }))
  expect(unsupported).toContain('not available in the catalogue')
  expect(unsupported).toContain('piano')
})

test('solver sentences are kept as the detail, with a hint', () => {
  const message = describePlanOutcome(outcome('not_verified', 'Selection exceeds the trusted budget, including delivery.'))
  expect(message).toContain('No layout passed')
  expect(message).toContain('Details: Selection exceeds the trusted budget, including delivery.')
  expect(message).toContain('larger budget')
  expect(message.endsWith('[not_verified]')).toBe(true)
})

test('a layout search timeout says so', () => {
  const message = describePlanOutcome(outcome('not_verified', 'Placement time budget exhausted.', { explanation: { state: 'timeout', message: '', facts: [] } }))
  expect(message).toContain('layout search timed out')
  expect(message).toContain('still unknown whether this furniture fits')
  expect(message).not.toContain('No layout passed')
})

test('a sentence reason with a code-only rejection explains the rejection code', () => {
  const message = describePlanOutcome(outcome('selection_rejected', 'Agent selection omits a required furniture category', { rejection_reason: 'missing_must_have' }))
  expect(message).toContain('must-have piece is missing')
  expect(message.endsWith('[selection_rejected · missing_must_have]')).toBe(true)
})

test('a verified outcome keeps its reason', () => {
  expect(describePlanOutcome(outcome('verified', 'all checks passed'))).toBe('all checks passed')
})

test('HTTP failures name the step, status and detail', () => {
  expect(describeHttpFailure('intake', 502, { detail: 'The language model is unavailable. Try again.' }))
    .toBe('Reading your wishes failed: The language model is unavailable. Try again. The AI service or a proxy failed. Try again in a moment. [HTTP 502 · intake]')
  expect(describeHttpFailure('planning', 504, null)).toBe('Planning failed: The server took too long to answer (gateway or function timeout). Try again. The answer had no readable error detail. [HTTP 504 · planning]')
  expect(describeHttpFailure('check', 422, { detail: [{ loc: ['body', 'room', 'width_cm'], msg: 'too small' }, { loc: ['body'], msg: 'x' }] }))
    .toContain('Invalid body.room.width_cm: too small (+1 more).')
})

test('network failures say the server was not reached', () => {
  expect(describeNetworkFailure('planning', new TypeError('Failed to fetch'))).toBe('Planning failed: the server could not be reached. Check your connection and try again. [network · planning · Failed to fetch]')
})
