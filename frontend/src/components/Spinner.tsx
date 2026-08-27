export interface SpinnerProps {
  label?: string
  size?: number | string
  className?: string
}

export function Spinner({ label = 'Loading', size = 20, className }: SpinnerProps) {
  return (
    <svg
      aria-label={label}
      className={['spinner', className].filter(Boolean).join(' ')}
      height={size}
      role="status"
      viewBox="0 0 24 24"
      width={size}
    >
      <circle className="spinner__track" cx="12" cy="12" fill="none" r="9" stroke="currentColor" strokeWidth="3" />
      <path className="spinner__indicator" d="M12 3a9 9 0 0 1 9 9" fill="none" stroke="currentColor" strokeLinecap="round" strokeWidth="3" />
    </svg>
  )
}
