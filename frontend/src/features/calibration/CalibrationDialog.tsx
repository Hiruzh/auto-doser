import { useEffect, useState, type FormEvent } from 'react'
import { api, getErrorMessage, isBlockedState } from '../../api/client'
import type { Pump, SystemState } from '../../api/types'
import { Dialog, Icon, Spinner, StatusBadge } from '../../components'

type CalibrationStep = 'intro' | 'starting' | 'running' | 'stopped' | 'completing' | 'success'

interface CalibrationDialogProps {
  open: boolean
  pump: Pump
  systemState: SystemState
  onClose: () => void
  onComplete: () => Promise<void>
  onEmergencyStop: () => Promise<void>
}

export function CalibrationDialog({
  open,
  pump,
  systemState,
  onClose,
  onComplete,
  onEmergencyStop,
}: CalibrationDialogProps) {
  const [step, setStep] = useState<CalibrationStep>('intro')
  const [measuredVolume, setMeasuredVolume] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [emergencyBusy, setEmergencyBusy] = useState(false)

  useEffect(() => {
    if (open) {
      setStep('intro')
      setMeasuredVolume('')
      setError(null)
    }
  }, [open, pump.id])

  useEffect(() => {
    if (step === 'starting' && systemState === 'CALIBRATING') {
      setStep('running')
      setError(null)
    }
    if ((step === 'starting' || step === 'running' || step === 'stopped') && isBlockedState(systemState)) {
      setError('Calibration was interrupted because the system entered a stopped or fault state.')
    }
  }, [step, systemState])

  const calibrationActive = step === 'starting' || step === 'running' || step === 'stopped' || step === 'completing'

  async function start() {
    setError(null)
    setStep('starting')
    try {
      await api.startCalibration(pump.id)
    } catch (caught) {
      setStep('intro')
      setError(getErrorMessage(caught))
    }
  }

  async function stop() {
    setError(null)
    try {
      await api.stopCalibration()
      setStep('stopped')
    } catch (caught) {
      setError(getErrorMessage(caught))
    }
  }

  async function complete(event: FormEvent) {
    event.preventDefault()
    const parsed = Number(measuredVolume)
    if (!Number.isFinite(parsed) || parsed <= 0) {
      return setError('Enter the measured amount in millilitres.')
    }
    setError(null)
    setStep('completing')
    try {
      await api.completeCalibration(parsed)
      await onComplete()
      setStep('success')
    } catch (caught) {
      setStep('stopped')
      setError(getErrorMessage(caught))
    }
  }

  async function emergencyStop() {
    setEmergencyBusy(true)
    try {
      await onEmergencyStop()
    } finally {
      setEmergencyBusy(false)
    }
  }

  return (
    <Dialog
      className="dialog--calibration"
      description="A guided measurement of the pump’s real flow rate."
      footer={
        step === 'intro' ? (
          <>
            <button className="button button--ghost" onClick={onClose} type="button">Cancel</button>
            <button className="button button--primary" onClick={() => void start()} type="button"><Icon name="calibrate" size={18} /> Start pump</button>
          </>
        ) : step === 'starting' ? (
          <button className="button button--emergency-outline" disabled={emergencyBusy} onClick={() => void emergencyStop()} type="button">
            <Icon name="emergency" size={18} /> Emergency stop
          </button>
        ) : step === 'running' ? (
          <button className="button button--stop button--full" onClick={() => void stop()} type="button"><Icon name="stop" size={22} /> Stop pump</button>
        ) : step === 'stopped' ? (
          <>
            <button className="button button--emergency-outline button--push-left" disabled={emergencyBusy} onClick={() => void emergencyStop()} type="button"><Icon name="emergency" size={18} /> Emergency stop</button>
            <button className="button button--primary" form="calibration-complete-form" type="submit"><Icon name="check" size={18} /> Complete calibration</button>
          </>
        ) : step === 'success' ? (
          <button className="button button--primary button--full" onClick={onClose} type="button"><Icon name="check" size={18} /> Done</button>
        ) : null
      }
      onClose={onClose}
      open={open}
      preventClose={calibrationActive}
      title={`Calibrate ${pump.name}`}
    >
      <ol className="calibration-steps">
        <li className={step === 'intro' || step === 'starting' ? 'is-current' : 'is-complete'}>
          <span className="step-number">1</span>
          <div>
            <strong>Prepare the measuring container</strong>
            <p>Place the dosing tube into a clean graduated container, then start the pump.</p>
          </div>
        </li>
        <li className={step === 'running' ? 'is-current' : ['stopped', 'completing', 'success'].includes(step) ? 'is-complete' : ''}>
          <span className="step-number">2</span>
          <div>
            <strong>Collect a measurable amount</strong>
            <p>Let the pump run, then press Stop. The pump uses its normal {Math.round(pump.pwm_duty_cycle * 100)}% power.</p>
          </div>
        </li>
        <li className={step === 'stopped' || step === 'completing' ? 'is-current' : step === 'success' ? 'is-complete' : ''}>
          <span className="step-number">3</span>
          <div>
            <strong>Enter the measured volume</strong>
            <p>Read the amount in the container and complete calibration.</p>
          </div>
        </li>
      </ol>

      {step === 'starting' ? (
        <div className="calibration-state calibration-state--starting" role="status">
          <Spinner size={24} />
          <div><strong>Start request queued</strong><span>Waiting for the device to confirm the pump is running…</span></div>
        </div>
      ) : null}
      {step === 'running' ? (
        <div className="calibration-state calibration-state--running" role="status">
          <span className="pulse-dot" />
          <div><strong>Pump is running</strong><span>Watch the container and stop at a clear measurement.</span></div>
        </div>
      ) : null}
      {step === 'stopped' || step === 'completing' ? (
        <form className="calibration-measurement" id="calibration-complete-form" onSubmit={(event) => void complete(event)}>
          <StatusBadge icon="check" tone="success">Pump stopped</StatusBadge>
          <label className="field">
            <span className="field__label">Measured amount</span>
            <div className="input-unit input-unit--large">
              <input autoFocus disabled={step === 'completing'} inputMode="decimal" min="0" onChange={(event) => setMeasuredVolume(event.target.value)} placeholder="0.0" step="0.1" type="number" value={measuredVolume} />
              <span>ml</span>
            </div>
          </label>
          {step === 'completing' ? <p className="submitting-line"><Spinner size={18} /> Saving calibration…</p> : null}
        </form>
      ) : null}
      {step === 'success' ? (
        <div className="success-state" role="status"><span className="success-state__icon"><Icon name="check" size={30} /></span><strong>Calibration saved</strong><p>{pump.name} is ready for volume-based dosing.</p></div>
      ) : null}
      {error ? <p className="form-error" role="alert">{error}</p> : null}
    </Dialog>
  )
}
