import { cleanup, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import { ApiError } from './api/client'
import type * as ApiClientModule from './api/client'
import type { Pump, Schedule, SystemStatus } from './api/types'

const apiMocks = vi.hoisted(() => ({
  getStatus: vi.fn<() => Promise<SystemStatus>>(),
  emergencyStop: vi.fn<() => Promise<SystemStatus>>(),
  reset: vi.fn<() => Promise<SystemStatus>>(),
  getPumps: vi.fn<() => Promise<Pump[]>>(),
  createPump: vi.fn(),
  updatePump: vi.fn(),
  deletePump: vi.fn(),
  queueDose: vi.fn(),
  getSchedule: vi.fn<(id: number) => Promise<Schedule>>(),
  setSchedule: vi.fn(),
  deleteSchedule: vi.fn(),
  startCalibration: vi.fn(),
  stopCalibration: vi.fn(),
  completeCalibration: vi.fn(),
}))

vi.mock('./api/client', async (importOriginal) => {
  const actual = await importOriginal<typeof ApiClientModule>()
  return { ...actual, api: apiMocks }
})

const uncalibratedPump: Pump = {
  id: 1,
  name: 'Alkalinity',
  gpio_pin: 17,
  pwm_duty_cycle: 0.75,
  calibration_ml_per_second: null,
  is_active: true,
}

const calibratedPump: Pump = {
  ...uncalibratedPump,
  name: 'Calcium',
  calibration_ml_per_second: 1.25,
}

describe('App', () => {
  afterEach(cleanup)

  beforeEach(() => {
    vi.clearAllMocks()
    apiMocks.getStatus.mockResolvedValue({ state: 'IDLE' })
    apiMocks.getPumps.mockResolvedValue([])
    apiMocks.getSchedule.mockRejectedValue(new ApiError('The requested item could not be found.', 404))
    apiMocks.queueDose.mockResolvedValue({ status: 'queued' })
    apiMocks.emergencyStop.mockResolvedValue({ state: 'EMERGENCY_STOPPED' })
    apiMocks.reset.mockResolvedValue({ state: 'IDLE' })
  })

  it('renders pump details and clearly identifies an uncalibrated pump', async () => {
    apiMocks.getPumps.mockResolvedValue([uncalibratedPump])

    render(<App />)

    expect(await screen.findByRole('heading', { name: 'Alkalinity' })).toBeInTheDocument()
    expect(screen.getByText('Calibration needed')).toBeInTheDocument()
    expect(screen.getByText('GPIO 17')).toBeInTheDocument()
    expect(screen.getByText('75% power')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Manual dose' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Set schedule' })).toBeDisabled()
  })

  it('treats a missing schedule response as a normal no-schedule state', async () => {
    apiMocks.getPumps.mockResolvedValue([calibratedPump])

    render(<App />)

    expect(await screen.findByText('No dosing schedule')).toBeInTheDocument()
    expect(screen.queryByText('Schedule unavailable')).not.toBeInTheDocument()
    expect(screen.getByText('1.25 ml/s')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Set schedule' })).toBeEnabled()
    expect(apiMocks.getSchedule).toHaveBeenCalledWith(calibratedPump.id)
  })

  it('shows API-unavailable feedback and recovers when Retry succeeds', async () => {
    const user = userEvent.setup()
    apiMocks.getStatus.mockRejectedValueOnce(new ApiError('Cannot reach Auto Doser.', 0))

    render(<App />)

    const alert = await screen.findByRole('alert')
    expect(within(alert).getByText('Device connection unavailable')).toBeInTheDocument()
    expect(within(alert).getByText('Cannot reach Auto Doser.')).toBeInTheDocument()
    expect(screen.getByText('Device offline')).toBeInTheDocument()

    apiMocks.getPumps.mockResolvedValue([calibratedPump])
    await user.click(within(alert).getByRole('button', { name: /retry/i }))

    expect(await screen.findByRole('heading', { name: 'Calcium' })).toBeInTheDocument()
    await waitFor(() => expect(screen.queryByText('Device connection unavailable')).not.toBeInTheDocument())
    expect(screen.getByText('Device connected')).toBeInTheDocument()
  })

  it('queues a manual dose and explains that it may not start immediately', async () => {
    const user = userEvent.setup()
    apiMocks.getPumps.mockResolvedValue([calibratedPump])

    render(<App />)
    await user.click(await screen.findByRole('button', { name: 'Manual dose' }))

    const dialog = screen.getByRole('dialog', { name: 'Manual dose · Calcium' })
    expect(within(dialog).getByText(/accepted request is queued; it may not start immediately/i)).toBeInTheDocument()
    await user.type(within(dialog).getByRole('spinbutton', { name: /^Single dose amount/ }), '2.5')
    await user.click(within(dialog).getByRole('button', { name: 'Queue dose' }))

    await waitFor(() => expect(apiMocks.queueDose).toHaveBeenCalledWith(calibratedPump.id, 2.5))
    expect(await screen.findByText('2.5 ml dose for Calcium was queued.')).toBeInTheDocument()
  })

  it('requires confirmation for emergency stop and permits a deliberate reset', async () => {
    const user = userEvent.setup()

    render(<App />)
    await screen.findByText('System ready')
    await user.click(screen.getByRole('button', { name: 'Stop all pumps' }))

    const dialog = screen.getByRole('dialog', { name: 'Activate emergency stop?' })
    expect(within(dialog).getByText(/immediately stops the active pump, cancels queued doses/i)).toBeInTheDocument()
    await user.click(within(dialog).getByRole('button', { name: 'Stop all pumps' }))

    expect(await screen.findByRole('heading', { name: 'Emergency stop is active' })).toBeInTheDocument()
    expect(apiMocks.emergencyStop).toHaveBeenCalledOnce()
    expect(screen.getByRole('button', { name: 'Stop all pumps' })).toBeDisabled()

    await user.click(screen.getByRole('button', { name: 'Reset system' }))

    await waitFor(() => expect(apiMocks.reset).toHaveBeenCalledOnce())
    expect(await screen.findByText('System reset. Automatic and manual operations are available again.')).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Emergency stop is active' })).not.toBeInTheDocument()
  })
})
