import { useEffect, useState, type FormEvent } from 'react'
import type { Pump } from '../../api/types'
import { Dialog, Icon, Spinner } from '../../components'

interface ManualDoseDialogProps {
  open: boolean
  pump: Pump
  busy: boolean
  error: string | null
  onClose: () => void
  onSubmit: (volumeMl: number) => Promise<void>
}

export function ManualDoseDialog({ open, pump, busy, error, onClose, onSubmit }: ManualDoseDialogProps) {
  const [volume, setVolume] = useState('')
  const [fieldError, setFieldError] = useState<string | null>(null)

  useEffect(() => {
    if (open) {
      setVolume('')
      setFieldError(null)
    }
  }, [open])

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const parsed = Number(volume)
    if (!Number.isFinite(parsed) || parsed <= 0) {
      return setFieldError('Enter a dose greater than 0 ml.')
    }
    setFieldError(null)
    await onSubmit(parsed)
  }

  return (
    <Dialog
      description="Manual dosing uses the same queue and safety checks as automatic dosing."
      footer={
        <>
          <button className="button button--ghost" disabled={busy} onClick={onClose} type="button">Cancel</button>
          <button className="button button--primary" disabled={busy} form="manual-dose-form" type="submit">
            {busy ? <Spinner label="Queueing dose" size={18} /> : <Icon name="dose" size={18} />}
            {busy ? 'Queueing…' : 'Queue dose'}
          </button>
        </>
      }
      onClose={onClose}
      open={open}
      preventClose={busy}
      title={`Manual dose · ${pump.name}`}
    >
      <form className="form-stack" id="manual-dose-form" onSubmit={(event) => void handleSubmit(event)}>
        <label className="field">
          <span className="field__label">Single dose amount</span>
          <div className="input-unit input-unit--large">
            <input autoFocus inputMode="decimal" min="0" onChange={(event) => setVolume(event.target.value)} placeholder="0.0" step="0.1" type="number" value={volume} />
            <span>ml</span>
          </div>
        </label>
        <p className="inline-notice"><Icon name="info" size={18} /> An accepted request is queued; it may not start immediately.</p>
        {fieldError || error ? <p className="form-error" role="alert">{fieldError ?? error}</p> : null}
      </form>
    </Dialog>
  )
}
