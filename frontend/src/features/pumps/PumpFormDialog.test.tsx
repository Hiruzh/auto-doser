import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { PumpInput } from '../../api/types'
import { PumpFormDialog } from './PumpFormDialog'

afterEach(cleanup)

describe('PumpFormDialog', () => {
  it('converts the displayed PWM percentage to the API duty-cycle fraction', async () => {
    const user = userEvent.setup()
    const onSubmit = vi.fn<(input: PumpInput) => Promise<void>>().mockResolvedValue(undefined)

    render(
      <PumpFormDialog
        busy={false}
        error={null}
        onClose={vi.fn()}
        onSubmit={onSubmit}
        open
        pump={null}
      />,
    )

    await user.type(screen.getByLabelText('Pump name'), 'Alkalinity')
    await user.type(screen.getByLabelText(/GPIO pin/), '17')
    const power = screen.getByLabelText(/Pump power/)
    await user.clear(power)
    await user.type(power, '42')
    const formElement = screen.getByRole('dialog').querySelector('form')
    expect(formElement).not.toBeNull()
    fireEvent.submit(formElement as HTMLFormElement)

    expect(onSubmit).toHaveBeenCalledWith({
      name: 'Alkalinity',
      gpio_pin: 17,
      pwm_duty_cycle: 0.42,
      is_active: true,
    })
  })

  it.each([
    ['an empty name', 'Pump name', '', 'Enter a name for this pump.'],
    ['a fractional GPIO pin', 'GPIO pin', '3.5', 'GPIO pin must be a non-negative whole number.'],
    ['a PWM percentage above 100', 'Pump power', '101', 'Pump power must be between 0 and 100%.'],
  ])('rejects %s', async (_case, label, value, message) => {
    const user = userEvent.setup()
    const onSubmit = vi.fn<(input: PumpInput) => Promise<void>>().mockResolvedValue(undefined)

    render(
      <PumpFormDialog
        busy={false}
        error={null}
        onClose={vi.fn()}
        onSubmit={onSubmit}
        open
        pump={null}
      />,
    )

    await user.type(screen.getByLabelText('Pump name'), 'Test pump')
    await user.type(screen.getByLabelText(/GPIO pin/), '17')
    const field = screen.getByLabelText(new RegExp(label))
    await user.clear(field)
    if (value) await user.type(field, value)
    const formElement = screen.getByRole('dialog').querySelector('form')
    expect(formElement).not.toBeNull()
    fireEvent.submit(formElement as HTMLFormElement)

    expect(screen.getByRole('alert')).toHaveTextContent(message)
    expect(onSubmit).not.toHaveBeenCalled()
  })

  it('shows an error returned by the backend and disables repeat submission while busy', () => {
    const onSubmit = vi.fn<(input: PumpInput) => Promise<void>>().mockResolvedValue(undefined)

    render(
      <PumpFormDialog
        busy
        error="GPIO pin is already assigned to another pump."
        onClose={vi.fn()}
        onSubmit={onSubmit}
        open
        pump={null}
      />,
    )

    expect(screen.getByRole('alert')).toHaveTextContent('GPIO pin is already assigned to another pump.')
    expect(screen.getByRole('button', { name: /Saving/ })).toBeDisabled()
  })
})
