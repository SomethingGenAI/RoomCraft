import { expect, test } from 'vitest'
import { roomFixture } from '../api/planning.fixtures'
import { briefInputs } from './brief'

const parse = (message: string) => briefInputs(message, roomFixture(), '750')

test('a budget or room change is a proposal for confirmation, never a furniture dimension', () => {
  expect(parse('Room: 3,8 m by 320 cm. Keep everything under €680.')).toEqual({width:380, depth:320, budget:'680'})
  expect(parse('I have 850 euros for my room.')).toEqual({width:390, depth:325, budget:'850'})
  expect(parse('Room 380 × 325 cm, bed 140 × 200 cm. A chair under €80.')).toEqual({width:380,depth:325,budget:'750'})
  expect(parse('For my room: 140 x 200 cm bed, budget €250 for a bed.')).toBeNull()
  expect(parse('A shelf for €20 and a 2 m by 1.5 m table.')).toBeNull()
  expect(parse('Room 390 x 325 cm and a total budget €750.')).toBeNull()
})

test.each(['room 3001 x 200 cm', 'room 2.015 × 3 m', 'room 4×4 m or room 3×3 m',
  'budget €900 and budget €500', 'budget €0', 'budget €399.99', 'budget €1,000'])(
  'invalid or conflicting settings do not automatically start planning (%s)',
  message => expect(typeof parse(message)).toBe('string'),
)
