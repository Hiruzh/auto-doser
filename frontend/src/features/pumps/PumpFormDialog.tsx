import { useEffect, useState, type FormEvent } from 'react'
import type { Pump, PumpInput, Schedule } from '../../api/types'
import { Dialog, Icon, Spinner } from '../../components'

interface PumpFormDialogProps {
  open: boolean
  pump: Pump | null
  schedule?: Schedule | null
  busy: boolean
  error: string | null
  onClose: () => void
  onSubmit: (input: PumpInput) => Promise<void>
}

interface FormState {
  name: string
  gpioPin: string
  pwmPercent: string
  isActive: boolean
}

const emptyForm: FormState = { name: '', gpioPin: '', pwmPercent: '30', isActive: true }

export function PumpFormDialog({
  open,
  pump,
  schedule,
  busy,
  error,
  onClose,
  onSubmit,
}: PumpFormDialogProps) {
  const [form, setForm] = useState<FormState>(emptyForm)
  const [fieldError, setFieldError] = useState<string | null>(null)
  const editing = pump !== null

  useEffect(() => {
    if (!open) return
    setForm(
      pump
        ? {
            name: pump.name,
            gpioPin: String(pump.gpio_pin),
            pwmPercent: String(Math.round(pump.pwm_duty_cycle * 100)),
            isActive: pump.is_active,
          }
        : emptyForm,
    )
    setFieldError(null)
  }, [open, pump])

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const name = form.name.trim()
    const gpioPin = Number(form.gpioPin)
    const pwmPercent = Number(form.pwmPercent)

    if (!name) return setFieldError('Enter a name for this pump.')
    if (!Number.isInteger(gpioPin) || gpioPin < 0) {
      return setFieldError('GPIO pin must be a non-negative whole number.')
    }
    if (!Number.isFinite(pwmPercent) || pwmPercent < 0 || pwmPercent > 100) {
      return setFieldError('Pump power must be between 0 and 100%.')
    }

    setFieldError(null)
    await onSubmit({
      name,
      gpio_pin: gpioPin,
      pwm_duty_cycle: pwmPercent / 100,
      is_active: editing ? form.isActive : true,
    })
  }

  const willDisableSchedule = editing && pump.is_active && !form.isActive && schedule?.is_active

  return (
    <Dialog
      description={
        editing
          ? 'Update the pump label and hardware channel. Calibration is preserved.'
          : 'Add the physical pump first. You’ll calibrate it before configuring automatic dosing.'
      }
      footer={
        <>
          <button className="button button--ghost" disabled={busy} onClick={onClose} type="button">
            Cancel
          </button>
          <button className="button button--primary" disabled={busy} form="pump-form" type="submit">
            {busy ? <Spinner label="Saving pump" size={18} /> : <Icon name={editing ? 'check' : 'plus'} size={18} />}
            {busy ? 'Saving…' : editing ? 'Save changes' : 'Add pump'}
          </button>
        </>
      }
      onClose={onClose}
      open={open}
      preventClose={busy}
      title={editing ? `Edit ${pump.name}` : 'Add a pump'}
    >
      <form className="form-stack" id="pump-form" onSubmit={(event) => void handleSubmit(event)}>
        <label className="field">
          <span className="field__label">Pump name</span>
          <input
            autoComplete="off"
            maxLength={60}
            onChange={(event) => setForm({ ...form, name: event.target.value })}
            placeholder="e.g. Alkalinity"
            value={form.name}
          />
        </label>
        <div className="field-row">
          <label className="field">
            <span className="field__label">GPIO pin</span>
            <input
              inputMode="numeric"
              min="0"
              onChange={(event) => setForm({ ...form, gpioPin: event.target.value })}
              placeholder="17"
              step="1"
              type="number"
              value={form.gpioPin}
            />
            <span className="field__hint">BCM pin number</span>
          </label>
          <label className="field">
            <span className="field__label">Pump power</span>
            <div className="input-unit">
              <input
                inputMode="decimal"
                max="100"
                min="0"
                onChange={(event) => setForm({ ...form, pwmPercent: event.target.value })}
                step="1"
                type="number"
                value={form.pwmPercent}
              />
              <span>%</span>
            </div>
            <span className="field__hint">Normal PWM duty cycle</span>
          </label>
        </div>
        {editing ? (
          <label className="switch-field">
            <span>
              <strong>Pump enabled</strong>
              <small>Disabled pumps cannot dose.</small>
            </span>
            <input
              checked={form.isActive}
              onChange={(event) => setForm({ ...form, isActive: event.target.checked })}
              role="switch"
              type="checkbox"
            />
          </label>
        ) : null}
        {willDisableSchedule ? (
          <p className="inline-notice inline-notice--warning">
            <Icon name="alert" size={18} /> Automatic dosing will also be disabled for safety.
          </p>
        ) : null}
        {fieldError || error ? <p className="form-error" role="alert">{fieldError ?? error}</p> : null}
      </form>
    </Dialog>
  )
}
