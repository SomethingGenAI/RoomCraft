import { render, screen } from '@testing-library/react'
import { expect, it } from 'vitest'
import { CourseFooter } from './CourseFooter'

it('links to the support page in a new tab', () => {
  render(<CourseFooter />)
  const link = screen.getByRole('link', { name: 'Buy us a coffee (opens in a new tab)' })
  expect(link).toHaveAttribute('href', 'https://buymeacoffee.com/roomcraft')
  expect(link).toHaveAttribute('target', '_blank')
  expect(link).toHaveAttribute('rel', 'noopener noreferrer')
})
