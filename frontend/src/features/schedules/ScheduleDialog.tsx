import { useEffect, useState, type FormEvent } from 'react'
import type { Pump, Schedule } from '../../api/types'
import { Dialog, Icon, Spinner, StatusBadge } from '../../components'

interface ScheduleDialogProps {
  open: boolean
  pump: Pump
  schedule: Schedule | null
  busy: boolean
  error: string | null
  onClose: () => void
  onSave: (schedule: Schedule) => Promise<void>
  onDelete: () => Promise<void>
}

interface ScheduleForm {
  dailyVolume: string
  dosesPerDay: string
  startTime: string
  isActive: boolean
}

export function ScheduleDialog({
  open,
  pump,
  schedule,
  busy,
  error,
  onClose,
  onSave,
  onDelete,
}: ScheduleDialogProps) {
  const [form, setForm] = useState<ScheduleForm>({
    dailyVolume: '', dosesPerDay: '4', startTime: '08:00', isActive: true,
  })
  const [fieldError, setFieldError] = useState<string | null>(null)
  const [confirmDelete, setConfirmDelete] = useState(false)

  useEffect(() => {
    if (!open) return
    setForm(
      schedule
        ? {
            dailyVolume: String(schedule.daily_volume_ml),
            dosesPerDay: String(schedule.doses_per_day),
            startTime: schedule.start_time.slice(0, 5),
            isActive: schedule.is_active,
          }
        : { dailyVolume: '', dosesPerDay: '4', startTime: '08:00', isActive: true },
    )
    setFieldError(null)
    setConfirmDelete(false)
  }, [open, schedule])

  const dailyVolume = Number(form.dailyVolume)
  const dosesPerDay = Number(form.dosesPerDay)
  const doseVolume = dailyVolume > 0 && dosesPerDay > 0 ? dailyVolume / dosesPerDay : null
  const interval = dosesPerDay > 0 ? 24 / dosesPerDay : null

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    if (!Number.isFinite(dailyVolume) || dailyVolume <= 0) {
      return setFieldError('Daily amount must be greater than 0 ml.')
    }
    if (!Number.isInteger(dosesPerDay) || dosesPerDay <= 0) {
      return setFieldError('Number of doses must be a positive whole number.')
    }
    if (!form.startTime) return setFieldError('Choose a first dose time.')
    setFieldError(null)
    await onSave({
      daily_volume_ml: dailyVolume,
      doses_per_day: dosesPerDay,
      start_time: form.startTime,
      is_active: form.isActive,
    })
  }

  return (
    <Dialog
      description={`Set the automatic daily dosing plan for ${pump.name}.`}
      footer={
        confirmDelete ? (
          <div className="confirm-strip">
            <span>Remove this schedule?</span>
            <button className="button button--ghost" disabled={busy} onClick={() => setConfirmDelete(false)} type="button">Keep it</button>
            <button className="button button--danger" disabled={busy} onClick={() => void onDelete()} type="button">
              {busy ? <Spinner size={18} /> : <Icon name="trash" size={18} />} Remove
            </button>
          </div>
        ) : (
          <>
            {schedule ? (
              <button className="button button--text-danger button--push-left" disabled={busy} onClick={() => setConfirmDelete(true)} type="button">
                <Icon name="trash" size={18} /> Remove schedule
              </button>
            ) : null}
            <button className="button button--ghost" disabled={busy} onClick={onClose} type="button">Cancel</button>
            <button className="button button--primary" disabled={busy} form="schedule-form" type="submit">
              {busy ? <Spinner label="Saving schedule" size={18} /> : <Icon name="check" size={18} />}
              {busy ? 'Saving…' : schedule ? 'Save schedule' : 'Create schedule'}
            </button>
          </>
        )
      }
      onClose={onClose}
      open={open}
      preventClose={busy}
      title={schedule ? 'Edit dosing schedule' : 'Configure dosing'}
    >
      <form className="form-stack" id="schedule-form" onSubmit={(event) => void handleSubmit(event)}>
        <div className="field-row">
          <label className="field">
            <span className="field__label">Daily amount</span>
            <div className="input-unit">
              <input inputMode="decimal" min="0" onChange={(event) => setForm({ ...form, dailyVolume: event.target.value })} step="0.1" type="number" value={form.dailyVolume} />
              <span>ml/day</span>
            </div>
          </label>
          <label className="field">
            <span className="field__label">Number of doses</span>
            <div className="input-unit">
              <input inputMode="numeric" min="1" onChange={(event) => setForm({ ...form, dosesPerDay: event.target.value })} step="1" type="number" value={form.dosesPerDay} />
              <span>per day</span>
            </div>
          </label>
        </div>
        <label className="field">
          <span className="field__label">First dose time</span>
          <input onChange={(event) => setForm({ ...form, startTime: event.target.value })} type="time" value={form.startTime} />
          <span className="field__hint">Device time (UTC). Doses are evenly spaced over 24 hours.</span>
        </label>
        <label className="switch-field">
          <span>
            <strong>Automatic dosing enabled</strong>
            <small>Turn off to keep this plan without running it.</small>
          </span>
          <input checked={form.isActive} onChange={(event) => setForm({ ...form, isActive: event.target.checked })} role="switch" type="checkbox" />
        </label>
        {doseVolume !== null ? (
          <div className="calculation-card" aria-live="polite">
            <StatusBadge icon="dose" tone="info">Calculated plan</StatusBadge>
            <strong>{doseVolume.toFixed(2)} ml per dose</strong>
            <span>Approximately every {formatHours(interval ?? 0)}</span>
          </div>
        ) : null}
        {fieldError || error ? <p className="form-error" role="alert">{fieldError ?? error}</p> : null}
      </form>
    </Dialog>
  )
}

function formatHours(hours: number): string {
  if (Number.isInteger(hours)) return `${hours} ${hours === 1 ? 'hour' : 'hours'}`
  const totalMinutes = Math.round(hours * 60)
  return `${Math.floor(totalMinutes / 60)}h ${totalMinutes % 60}m`
}
