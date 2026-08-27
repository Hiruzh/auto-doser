export type SystemState =
  | 'STARTING'
  | 'IDLE'
  | 'DOSING'
  | 'CALIBRATING'
  | 'FAULT'
  | 'EMERGENCY_STOPPED'

export interface SystemStatus {
  state: SystemState
}

export interface Pump {
  id: number
  name: string
  gpio_pin: number
  pwm_duty_cycle: number
  calibration_ml_per_second: number | null
  is_active: boolean
}

export interface PumpInput {
  name: string
  gpio_pin: number
  pwm_duty_cycle: number
  is_active: boolean
}

export interface Schedule {
  daily_volume_ml: number
  doses_per_day: number
  start_time: string
  is_active: boolean
}

export interface PumpWithSchedule extends Pump {
  schedule: Schedule | null
}

export interface QueuedResponse {
  status: 'queued'
}
