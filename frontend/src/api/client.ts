import type {
  Pump,
  PumpInput,
  QueuedResponse,
  Schedule,
  SystemState,
  SystemStatus,
} from './types'

const configuredBaseUrl = import.meta.env.VITE_API_BASE_URL as string | undefined
const API_BASE_URL = configuredBaseUrl?.replace(/\/$/, '') ?? ''

interface ValidationIssue {
  loc?: Array<string | number>
  msg?: string
}

interface ErrorBody {
  detail?: string | ValidationIssue[]
}

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

function errorMessage(body: ErrorBody | null, status: number): string {
  if (typeof body?.detail === 'string') return body.detail
  if (Array.isArray(body?.detail)) {
    return body.detail
      .map((issue) => {
        const field = issue.loc?.at(-1)
        return field ? `${String(field).replaceAll('_', ' ')}: ${issue.msg ?? 'Invalid value'}` : issue.msg
      })
      .filter(Boolean)
      .join('. ')
  }
  if (status === 404) return 'The requested item could not be found.'
  if (status === 409) return 'This request conflicts with the current system state.'
  return `The device returned an unexpected error (${status}).`
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: {
        Accept: 'application/json',
        ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
        ...init?.headers,
      },
    })
  } catch {
    throw new ApiError('Cannot reach Auto Doser. Check that the device is powered on and connected.', 0)
  }

  if (!response.ok) {
    let body: ErrorBody | null = null
    try {
      body = (await response.json()) as ErrorBody
    } catch {
      // The fallback below is intentionally user-facing rather than raw response text.
    }
    throw new ApiError(errorMessage(body, response.status), response.status)
  }

  if (response.status === 204 || response.headers.get('content-length') === '0') {
    return undefined as T
  }

  const text = await response.text()
  return (text ? JSON.parse(text) : undefined) as T
}

export const api = {
  getHealth: () => request<{ status: 'ok' }>('/api/v1/health'),
  getStatus: () => request<SystemStatus>('/api/v1/status'),
  emergencyStop: () => request<SystemStatus>('/api/v1/emergency-stop', { method: 'POST' }),
  reset: () => request<SystemStatus>('/api/v1/reset', { method: 'POST' }),

  getPumps: () => request<Pump[]>('/api/v1/pumps'),
  createPump: (pump: PumpInput) =>
    request<Pump>('/api/v1/pumps', { method: 'POST', body: JSON.stringify(pump) }),
  updatePump: (id: number, pump: PumpInput) =>
    request<Pump>(`/api/v1/pumps/${id}`, { method: 'PUT', body: JSON.stringify(pump) }),
  deletePump: (id: number) => request<void>(`/api/v1/pumps/${id}`, { method: 'DELETE' }),
  queueDose: (id: number, volumeMl: number) =>
    request<QueuedResponse>(`/api/v1/pumps/${id}/dose`, {
      method: 'POST',
      body: JSON.stringify({ volume_ml: volumeMl }),
    }),

  getSchedule: (id: number) => request<Schedule>(`/api/v1/pumps/${id}/schedule`),
  setSchedule: (id: number, schedule: Schedule) =>
    request<Schedule>(`/api/v1/pumps/${id}/schedule`, {
      method: 'PUT',
      body: JSON.stringify(schedule),
    }),
  deleteSchedule: (id: number) =>
    request<void>(`/api/v1/pumps/${id}/schedule`, { method: 'DELETE' }),

  startCalibration: (id: number) =>
    request<void>(`/api/v1/calibration/start/${id}`, { method: 'POST' }),
  stopCalibration: () => request<void>('/api/v1/calibration/stop', { method: 'POST' }),
  completeCalibration: (measuredVolumeMl: number) =>
    request<void>('/api/v1/calibration/complete', {
      method: 'POST',
      body: JSON.stringify({ measured_volume_ml: measuredVolumeMl }),
    }),
}

export function isBlockedState(state: SystemState): boolean {
  return state === 'FAULT' || state === 'EMERGENCY_STOPPED'
}

export function getErrorMessage(error: unknown): string {
  return error instanceof Error ? error.message : 'Something went wrong. Please try again.'
}
