import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Pump, Schedule } from '../../api/types'
import { ScheduleDialog } from './ScheduleDialog'

afterEach(cleanup)

const pump: Pump = {
  id: 7,
  name: 'Calcium',
  gpio_pin: 22,
  pwm_duty_cycle: 0.4,
  calibration_ml_per_second: 1.25,
  is_active: true,
}

function renderDialog(schedule: Schedule | null, onSave = vi.fn<(value: Schedule) => Promise<void>>().mockResolvedValue(undefined)) {
  render(
    <ScheduleDialog
      busy={false}
      error={null}
      onClose={vi.fn()}
      onDelete={vi.fn().mockResolvedValue(undefined)}
      onSave={onSave}
      open
      pump={pump}
      schedule={schedule}
    />,
  )
  return onSave
}

describe('ScheduleDialog', () => {
  it('submits a newly configured schedule', async () => {
    const user = userEvent.setup()
    const onSave = renderDialog(null)

    await user.type(screen.getByLabelText(/Daily amount/), '12.5')
    const doses = screen.getByLabelText(/Number of doses/)
    await user.clear(doses)
    await user.type(doses, '5')
    const firstDose = screen.getByLabelText(/First dose time/)
    await user.clear(firstDose)
    await user.type(firstDose, '06:30')
    await user.click(screen.getByRole('button', { name: 'Create schedule' }))

    expect(onSave).toHaveBeenCalledWith({
      daily_volume_ml: 12.5,
      doses_per_day: 5,
      start_time: '06:30',
      is_active: true,
    })
  })

  it('loads and submits edits to an existing schedule', async () => {
    const user = userEvent.setup()
    const schedule: Schedule = {
      daily_volume_ml: 8,
      doses_per_day: 4,
      start_time: '08:00:00',
      is_active: true,
    }
    const onSave = renderDialog(schedule)

    const dailyAmount = screen.getByLabelText(/Daily amount/)
    await user.clear(dailyAmount)
    await user.type(dailyAmount, '9.6')
    await user.click(screen.getByRole('switch'))
    await user.click(screen.getByRole('button', { name: 'Save schedule' }))

    expect(onSave).toHaveBeenCalledWith({
      daily_volume_ml: 9.6,
      doses_per_day: 4,
      start_time: '08:00',
      is_active: false,
    })
  })
})
