import { useCallback, useEffect, useState } from 'react'
import { api, ApiError, getErrorMessage, isBlockedState } from './api/client'
import type { PumpInput, Schedule, SystemState, SystemStatus } from './api/types'
import { Dialog, Icon, Spinner, StatusBadge } from './components'
import { CalibrationDialog } from './features/calibration/CalibrationDialog'
import { ManualDoseDialog } from './features/dosing/ManualDoseDialog'
import { PumpCard, type PumpCardData } from './features/pumps/PumpCard'
import { PumpFormDialog } from './features/pumps/PumpFormDialog'
import { ScheduleDialog } from './features/schedules/ScheduleDialog'

interface Notice {
  tone: 'success' | 'error'
  message: string
}

function App() {
  const [status, setStatus] = useState<SystemStatus>({ state: 'STARTING' })
  const [pumps, setPumps] = useState<PumpCardData[]>([])
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [refreshing, setRefreshing] = useState(false)
  const [notice, setNotice] = useState<Notice | null>(null)
  const [pumpDialogOpen, setPumpDialogOpen] = useState(false)
  const [editingPump, setEditingPump] = useState<PumpCardData | null>(null)
  const [schedulePump, setSchedulePump] = useState<PumpCardData | null>(null)
  const [dosePump, setDosePump] = useState<PumpCardData | null>(null)
  const [calibrationPump, setCalibrationPump] = useState<PumpCardData | null>(null)
  const [deletePump, setDeletePump] = useState<PumpCardData | null>(null)
  const [emergencyDialogOpen, setEmergencyDialogOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)

  const refreshDashboard = useCallback(async (showLoading = false) => {
    if (showLoading) setLoading(true)
    else setRefreshing(true)
    try {
      const [nextStatus, pumpList] = await Promise.all([api.getStatus(), api.getPumps()])
      const pumpsWithSchedules = await Promise.all(
        pumpList.map(async (pump): Promise<PumpCardData> => {
          try {
            return { ...pump, schedule: await api.getSchedule(pump.id) }
          } catch (error) {
            if (error instanceof ApiError && error.status === 404) return { ...pump, schedule: null }
            return { ...pump, schedule: null, scheduleError: getErrorMessage(error) }
          }
        }),
      )
      setStatus(nextStatus)
      setPumps(pumpsWithSchedules)
      setLoadError(null)
    } catch (error) {
      setLoadError(getErrorMessage(error))
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [])

  useEffect(() => { void refreshDashboard(true) }, [refreshDashboard])

  useEffect(() => {
    const timer = window.setInterval(() => {
      void api.getStatus()
        .then((nextStatus) => { setStatus(nextStatus); setLoadError(null) })
        .catch((error: unknown) => setLoadError(getErrorMessage(error)))
    }, 2500)
    return () => window.clearInterval(timer)
  }, [])

  function beginAction() { setBusy(true); setActionError(null) }
  function failAction(error: unknown) { setActionError(getErrorMessage(error)); setBusy(false) }
  function closeActions() {
    if (busy) return
    setPumpDialogOpen(false); setEditingPump(null); setSchedulePump(null); setDosePump(null); setDeletePump(null); setActionError(null)
  }

  async function savePump(input: PumpInput) {
    beginAction()
    try {
      if (editingPump) {
        if (editingPump.is_active && !input.is_active && editingPump.schedule?.is_active) {
          await api.setSchedule(editingPump.id, { ...editingPump.schedule, is_active: false })
        }
        await api.updatePump(editingPump.id, input)
        setNotice({ tone: 'success', message: `${input.name} was updated.` })
      } else {
        const created = await api.createPump(input)
        setNotice({ tone: 'success', message: `${created.name} was added. Calibrate it next.` })
      }
      setBusy(false); setPumpDialogOpen(false); setEditingPump(null)
      await refreshDashboard()
    } catch (error) { failAction(error) }
  }

  async function saveSchedule(schedule: Schedule) {
    if (!schedulePump) return
    beginAction()
    try {
      await api.setSchedule(schedulePump.id, schedule)
      setNotice({ tone: 'success', message: `${schedulePump.name} dosing schedule was saved.` })
      setBusy(false); setSchedulePump(null); await refreshDashboard()
    } catch (error) { failAction(error) }
  }

  async function removeSchedule() {
    if (!schedulePump) return
    beginAction()
    try {
      await api.deleteSchedule(schedulePump.id)
      setNotice({ tone: 'success', message: `${schedulePump.name} automatic schedule was removed.` })
      setBusy(false); setSchedulePump(null); await refreshDashboard()
    } catch (error) { failAction(error) }
  }

  async function queueManualDose(volumeMl: number) {
    if (!dosePump) return
    beginAction()
    try {
      await api.queueDose(dosePump.id, volumeMl)
      setNotice({ tone: 'success', message: `${formatNumber(volumeMl)} ml dose for ${dosePump.name} was queued.` })
      setBusy(false); setDosePump(null); setStatus(await api.getStatus())
    } catch (error) { failAction(error) }
  }

  async function confirmDeletePump() {
    if (!deletePump) return
    beginAction()
    try {
      if (deletePump.schedule) await api.deleteSchedule(deletePump.id)
      await api.deletePump(deletePump.id)
      setNotice({ tone: 'success', message: `${deletePump.name} and its dosing schedule were removed.` })
      setBusy(false); setDeletePump(null); await refreshDashboard()
    } catch (error) { failAction(error) }
  }

  async function executeEmergencyStop() {
    setBusy(true); setActionError(null)
    try {
      setStatus(await api.emergencyStop()); setCalibrationPump(null); setEmergencyDialogOpen(false); setNotice(null)
    } catch (error) { setActionError(getErrorMessage(error)) }
    finally { setBusy(false) }
  }

  async function resetSystem() {
    setBusy(true); setActionError(null)
    try {
      setStatus(await api.reset())
      setNotice({ tone: 'success', message: 'System reset. Automatic and manual operations are available again.' })
      await refreshDashboard()
    } catch (error) { setActionError(getErrorMessage(error)) }
    finally { setBusy(false) }
  }

  const stateMeta = getStateMeta(status.state)

  return (
    <div className="app">
      <header className="topbar"><div className="topbar__inner">
        <a aria-label="Auto Doser home" className="brand" href="#main-content"><span className="brand__mark"><Icon name="droplet" size={23} /></span><span><strong>Auto Doser</strong><small>Device control</small></span></a>
        <div className="system-actions"><StatusBadge icon={stateMeta.icon} tone={stateMeta.tone}>{stateMeta.label}</StatusBadge><button className="button button--emergency" disabled={status.state === 'EMERGENCY_STOPPED'} onClick={() => { setActionError(null); setEmergencyDialogOpen(true) }} type="button"><Icon name="emergency" size={19} /><span>Stop all pumps</span></button></div>
      </div></header>

      <main className="app-shell" id="main-content">
        {loadError ? <section className="connectivity-banner" role="alert"><Icon name="alert" size={22} /><div><strong>Device connection unavailable</strong><span>{loadError}</span></div><button className="button button--light" disabled={refreshing} onClick={() => void refreshDashboard()} type="button">{refreshing ? <Spinner size={18} /> : <Icon name="refresh" size={18} />} Retry</button></section> : null}
        {isBlockedState(status.state) ? (
          <section className={`safety-banner safety-banner--${status.state === 'FAULT' ? 'fault' : 'emergency'}`} role="alert">
            <div className="safety-banner__icon"><Icon name={status.state === 'FAULT' ? 'alert' : 'emergency'} size={28} /></div>
            <div><span className="eyebrow">Action required</span><h1>{status.state === 'FAULT' ? 'System fault detected' : 'Emergency stop is active'}</h1><p>{status.state === 'FAULT' ? 'Pump operations are blocked. Check the physical setup and application logs before resetting.' : 'All current and queued pump operations have been stopped. Reset deliberately when it is safe to resume.'}</p></div>
            <button className="button button--light" disabled={busy} onClick={() => void resetSystem()} type="button">{busy ? <Spinner size={18} /> : <Icon name="refresh" size={18} />} Reset system</button>
            {actionError ? <p className="safety-banner__error" role="alert">{actionError}</p> : null}
          </section>
        ) : status.state === 'CALIBRATING' && !calibrationPump ? <section className="operation-banner" role="status"><span className="pulse-dot" /><div><strong>Calibration in progress</strong><span>A calibration was started from another session. Use Stop all pumps if its state is uncertain.</span></div></section>
          : status.state === 'DOSING' ? <section className="operation-banner" role="status"><Spinner size={21} /><div><strong>Dose in progress</strong><span>The device is currently operating a pump. Other requests will wait in the queue.</span></div></section> : null}

        {notice ? <div className={`notice notice--${notice.tone}`} role="status"><Icon name={notice.tone === 'success' ? 'check' : 'alert'} size={19} /><span>{notice.message}</span><button aria-label="Dismiss message" onClick={() => setNotice(null)} type="button"><Icon name="close" size={17} /></button></div> : null}
        <section className="page-heading"><div><span className="eyebrow">Dosing channels</span><h1>Your pumps</h1><p>Configure, calibrate, and monitor every dosing channel from one place.</p></div><button className="button button--primary" onClick={() => { setEditingPump(null); setActionError(null); setPumpDialogOpen(true) }} type="button"><Icon name="plus" size={19} /> Add pump</button></section>

        {loading ? <div className="loading-state"><Spinner label="Loading pumps" size={34} /><strong>Connecting to Auto Doser…</strong></div>
          : pumps.length === 0 && !loadError ? <section className="empty-state"><span className="empty-state__icon"><Icon name="pump" size={36} /></span><span className="eyebrow">Fresh setup</span><h2>Add your first dosing pump</h2><p>Connect a physical channel, calibrate its flow, then create a safe automatic dosing plan.</p><button className="button button--primary" onClick={() => { setEditingPump(null); setPumpDialogOpen(true) }} type="button"><Icon name="plus" size={19} /> Add first pump</button></section>
            : <div className="pump-grid">{pumps.map((pump) => <PumpCard key={pump.id} onCalibrate={() => setCalibrationPump(pump)} onDelete={() => { setActionError(null); setDeletePump(pump) }} onDose={() => { setActionError(null); setDosePump(pump) }} onEdit={() => { setActionError(null); setEditingPump(pump); setPumpDialogOpen(true) }} onSchedule={() => { setActionError(null); setSchedulePump(pump) }} pump={pump} systemState={status.state} />)}</div>}
      </main>

      <footer className="app-footer"><span><span className={`health-dot ${loadError ? 'health-dot--offline' : ''}`} /> {loadError ? 'Device offline' : 'Device connected'}</span><span>Safety-first local control</span></footer>
      <PumpFormDialog busy={busy} error={actionError} onClose={closeActions} onSubmit={savePump} open={pumpDialogOpen} pump={editingPump} schedule={editingPump?.schedule} />
      {schedulePump ? <ScheduleDialog busy={busy} error={actionError} onClose={closeActions} onDelete={removeSchedule} onSave={saveSchedule} open pump={schedulePump} schedule={schedulePump.schedule} /> : null}
      {dosePump ? <ManualDoseDialog busy={busy} error={actionError} onClose={closeActions} onSubmit={queueManualDose} open pump={dosePump} /> : null}
      {calibrationPump ? <CalibrationDialog onClose={() => setCalibrationPump(null)} onComplete={async () => { await refreshDashboard(); setNotice({ tone: 'success', message: `${calibrationPump.name} calibration was saved.` }) }} onEmergencyStop={executeEmergencyStop} open pump={calibrationPump} systemState={status.state} /> : null}

      <Dialog description="This immediately stops the active pump, cancels queued doses, and blocks new operations until you reset the system." footer={<><button className="button button--ghost" disabled={busy} onClick={() => setEmergencyDialogOpen(false)} type="button">Keep running</button><button className="button button--emergency" disabled={busy} onClick={() => void executeEmergencyStop()} type="button">{busy ? <Spinner size={18} /> : <Icon name="emergency" size={18} />} Stop all pumps</button></>} onClose={() => setEmergencyDialogOpen(false)} open={emergencyDialogOpen} preventClose={busy} title="Activate emergency stop?"><p className="inline-notice inline-notice--danger"><Icon name="alert" size={20} /> Only reset after checking that it is physically safe to resume dosing.</p>{actionError ? <p className="form-error" role="alert">{actionError}</p> : null}</Dialog>
      <Dialog description="This removes the pump configuration from Auto Doser. Calibration cannot be recovered." footer={<><button className="button button--ghost" disabled={busy} onClick={closeActions} type="button">Cancel</button><button className="button button--danger" disabled={busy} onClick={() => void confirmDeletePump()} type="button">{busy ? <Spinner size={18} /> : <Icon name="trash" size={18} />} Delete pump</button></>} onClose={closeActions} open={deletePump !== null} preventClose={busy} title={`Delete ${deletePump?.name ?? 'pump'}?`}>{deletePump?.schedule ? <p className="inline-notice inline-notice--warning"><Icon name="schedule" size={20} /> Its automatic dosing schedule will be removed first.</p> : null}{actionError ? <p className="form-error" role="alert">{actionError}</p> : null}</Dialog>
    </div>
  )
}

function getStateMeta(state: SystemState): { label: string; tone: 'neutral' | 'success' | 'warning' | 'danger' | 'info'; icon: 'check' | 'dose' | 'calibrate' | 'alert' | 'emergency' | 'refresh' } {
  switch (state) {
    case 'IDLE': return { label: 'System ready', tone: 'success', icon: 'check' }
    case 'DOSING': return { label: 'Dosing', tone: 'info', icon: 'dose' }
    case 'CALIBRATING': return { label: 'Calibrating', tone: 'warning', icon: 'calibrate' }
    case 'FAULT': return { label: 'System fault', tone: 'danger', icon: 'alert' }
    case 'EMERGENCY_STOPPED': return { label: 'Emergency stopped', tone: 'danger', icon: 'emergency' }
    case 'STARTING': return { label: 'Connecting', tone: 'neutral', icon: 'refresh' }
  }
}

function formatNumber(value: number): string { return value.toLocaleString(undefined, { maximumFractionDigits: 2 }) }

export default App
