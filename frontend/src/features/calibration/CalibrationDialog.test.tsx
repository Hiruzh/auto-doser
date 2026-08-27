import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { api, ApiError } from '../../api/client'
import type { Pump, SystemState } from '../../api/types'
import { CalibrationDialog } from './CalibrationDialog'

afterEach(cleanup)

const pump: Pump = {
  id: 12,
  name: 'Magnesium',
  gpio_pin: 24,
  pwm_duty_cycle: 0.35,
  calibration_ml_per_second: null,
  is_active: true,
}

interface HarnessProps {
  systemState: SystemState
  onComplete?: () => Promise<void>
}

function renderCalibration({
  systemState,
  onComplete = vi.fn().mockResolvedValue(undefined),
}: HarnessProps) {
  const props = {
    open: true,
    pump,
    systemState,
    onClose: vi.fn(),
    onComplete,
    onEmergencyStop: vi.fn().mockResolvedValue(undefined),
  }
  const view = render(<CalibrationDialog {...props} />)
  return {
    ...view,
    onComplete,
    setSystemState(nextState: SystemState) {
      props.systemState = nextState
      view.rerender(<CalibrationDialog {...props} />)
    },
  }
}

describe('CalibrationDialog', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
  })

  it('moves from queued start through running, stopped, and completed states', async () => {
    const user = userEvent.setup()
    let resolveStart: (() => void) | undefined
    const startRequest = new Promise<void>((resolve) => { resolveStart = resolve })
    const startSpy = vi.spyOn(api, 'startCalibration').mockReturnValue(startRequest)
    const stopSpy = vi.spyOn(api, 'stopCalibration').mockResolvedValue(undefined)
    const completeSpy = vi.spyOn(api, 'completeCalibration').mockResolvedValue(undefined)
    const onComplete = vi.fn().mockResolvedValue(undefined)
    const view = renderCalibration({ systemState: 'IDLE', onComplete })

    await user.dblClick(screen.getByRole('button', { name: 'Start pump' }))

    expect(startSpy).toHaveBeenCalledOnce()
    expect(screen.getByText('Start request queued')).toBeInTheDocument()

    resolveStart?.()
    view.setSystemState('CALIBRATING')
    expect(await screen.findByText('Pump is running')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Stop pump' }))
    expect(stopSpy).toHaveBeenCalledOnce()
    expect(await screen.findByText('Pump stopped')).toBeInTheDocument()

    await user.type(screen.getByLabelText(/Measured amount/), '18.4')
    await user.click(screen.getByRole('button', { name: 'Complete calibration' }))

    await waitFor(() => expect(completeSpy).toHaveBeenCalledWith(18.4))
    expect(onComplete).toHaveBeenCalledOnce()
    expect(await screen.findByText('Calibration saved')).toBeInTheDocument()
  })

  it('returns to the intro step and displays a backend start error', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'startCalibration').mockRejectedValue(
      new ApiError('Another calibration is already active.', 409),
    )
    renderCalibration({ systemState: 'IDLE' })

    await user.click(screen.getByRole('button', { name: 'Start pump' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Another calibration is already active.')
    expect(screen.getByRole('button', { name: 'Start pump' })).toBeEnabled()
  })

  it('displays a backend completion error and keeps the measurement step available', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'startCalibration').mockResolvedValue(undefined)
    vi.spyOn(api, 'stopCalibration').mockResolvedValue(undefined)
    vi.spyOn(api, 'completeCalibration').mockRejectedValue(
      new ApiError('Measured volume is outside the safe calibration range.', 422),
    )
    const view = renderCalibration({ systemState: 'IDLE' })

    await user.click(screen.getByRole('button', { name: 'Start pump' }))
    view.setSystemState('CALIBRATING')
    await user.click(await screen.findByRole('button', { name: 'Stop pump' }))
    await user.type(await screen.findByLabelText(/Measured amount/), '500')
    await user.click(screen.getByRole('button', { name: 'Complete calibration' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Measured volume is outside the safe calibration range.',
    )
    expect(screen.getByLabelText(/Measured amount/)).toBeEnabled()
    expect(screen.getByRole('button', { name: 'Complete calibration' })).toBeEnabled()
  })
})
