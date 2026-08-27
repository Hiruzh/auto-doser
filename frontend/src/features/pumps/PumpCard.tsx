import type { PumpWithSchedule, SystemState } from '../../api/types'
import { Icon, StatusBadge } from '../../components'

export interface PumpCardData extends PumpWithSchedule {
  scheduleError?: string
}

interface PumpCardProps {
  pump: PumpCardData
  systemState: SystemState
  onCalibrate: () => void
  onDelete: () => void
  onDose: () => void
  onEdit: () => void
  onSchedule: () => void
}

export function PumpCard({ pump, systemState, onCalibrate, onDelete, onDose, onEdit, onSchedule }: PumpCardProps) {
  const calibrated = pump.calibration_ml_per_second !== null
  const blocked = systemState === 'FAULT' || systemState === 'EMERGENCY_STOPPED'
  const canOperate = pump.is_active && calibrated && !blocked

  return (
    <article className={`pump-card ${!pump.is_active ? 'pump-card--inactive' : ''}`}>
      <header className="pump-card__header">
        <div className="pump-identity">
          <span className="pump-icon"><Icon name="pump" size={22} /></span>
          <div><h2>{pump.name}</h2><span>Pump {pump.id}</span></div>
        </div>
        <StatusBadge icon={pump.is_active ? 'check' : 'pause'} tone={pump.is_active ? 'success' : 'neutral'}>
          {pump.is_active ? 'Enabled' : 'Disabled'}
        </StatusBadge>
      </header>

      {!calibrated ? (
        <div className="setup-callout">
          <span><Icon name="calibrate" size={22} /></span>
          <div><strong>Calibration needed</strong><p>Measure this pump’s flow before setting a schedule or dosing by volume.</p></div>
          <button className="button button--compact button--primary" disabled={!pump.is_active || blocked} onClick={onCalibrate} type="button">Calibrate</button>
        </div>
      ) : (
        <div className="pump-metrics">
          <div><span>Daily amount</span><strong>{pump.schedule ? `${formatNumber(pump.schedule.daily_volume_ml)} ml` : 'Not set'}</strong></div>
          <div><span>Doses</span><strong>{pump.schedule ? `${pump.schedule.doses_per_day} / day` : '—'}</strong></div>
          <div><span>Flow rate</span><strong>{formatNumber(pump.calibration_ml_per_second ?? 0, 3)} ml/s</strong></div>
        </div>
      )}

      {calibrated ? (
        <div className="schedule-summary">
          <div className="schedule-summary__icon"><Icon name="schedule" size={19} /></div>
          {pump.scheduleError ? (
            <div><strong>Schedule unavailable</strong><span>{pump.scheduleError}</span></div>
          ) : pump.schedule ? (
            <div>
              <strong>{pump.schedule.is_active ? 'Automatic dosing active' : 'Automatic dosing paused'}</strong>
              <span>{formatNumber(pump.schedule.daily_volume_ml / pump.schedule.doses_per_day, 2)} ml per dose · first at {pump.schedule.start_time.slice(0, 5)} UTC</span>
            </div>
          ) : (
            <div><strong>No dosing schedule</strong><span>Configure evenly spaced doses across the day.</span></div>
          )}
          {!pump.scheduleError ? <StatusBadge tone={pump.schedule?.is_active ? 'success' : 'neutral'}>{pump.schedule?.is_active ? 'On' : 'Off'}</StatusBadge> : null}
        </div>
      ) : null}

      <footer className="pump-card__actions">
        <button className="button button--secondary" disabled={!canOperate} onClick={onDose} title={!canOperate ? operationReason(pump, blocked) : undefined} type="button"><Icon name="dose" size={18} /> Manual dose</button>
        <button className="button button--secondary" disabled={!calibrated || blocked || Boolean(pump.scheduleError)} onClick={onSchedule} type="button"><Icon name="schedule" size={18} /> {pump.schedule ? 'Edit schedule' : 'Set schedule'}</button>
        <div className="pump-card__more">
          <button aria-label={`Recalibrate ${pump.name}`} className="icon-button" disabled={!pump.is_active || blocked} onClick={onCalibrate} title="Calibrate" type="button"><Icon name="calibrate" /></button>
          <button aria-label={`Edit ${pump.name}`} className="icon-button" onClick={onEdit} title="Edit pump" type="button"><Icon name="edit" /></button>
          <button aria-label={`Delete ${pump.name}`} className="icon-button icon-button--danger" onClick={onDelete} title="Delete pump" type="button"><Icon name="trash" /></button>
        </div>
      </footer>
      <div className="hardware-strip"><span>GPIO {pump.gpio_pin}</span><span>{Math.round(pump.pwm_duty_cycle * 100)}% power</span></div>
    </article>
  )
}

function formatNumber(value: number, digits = 1): string {
  return value.toLocaleString(undefined, { maximumFractionDigits: digits })
}

function operationReason(pump: PumpWithSchedule, blocked: boolean): string {
  if (blocked) return 'System must be reset before dosing.'
  if (!pump.is_active) return 'Enable this pump before dosing.'
  return 'Calibrate this pump before dosing.'
}
