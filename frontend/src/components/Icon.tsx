import type { SVGProps } from 'react'

export type IconName =
  | 'alert'
  | 'calibrate'
  | 'check'
  | 'chevronRight'
  | 'close'
  | 'dose'
  | 'droplet'
  | 'edit'
  | 'emergency'
  | 'info'
  | 'pause'
  | 'plus'
  | 'pump'
  | 'refresh'
  | 'schedule'
  | 'settings'
  | 'stop'
  | 'trash'

export interface IconProps extends Omit<SVGProps<SVGSVGElement>, 'children' | 'name'> {
  name: IconName
  size?: number | string
  label?: string
}

const paths: Record<IconName, React.ReactNode> = {
  alert: <path d="M12 3 2.8 20h18.4L12 3Zm0 6v5m0 3v.01" />,
  calibrate: (
    <>
      <path d="M4 20h16M7 16V7a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v9" />
      <path d="M9 9h6M10 13h4M12 2v3" />
    </>
  ),
  check: <path d="m5 12 4 4L19 6" />,
  chevronRight: <path d="m9 18 6-6-6-6" />,
  close: <path d="m6 6 12 12M18 6 6 18" />,
  dose: (
    <>
      <path d="M12 3c-2.7 3.4-5 6.1-5 9a5 5 0 0 0 10 0c0-2.9-2.3-5.6-5-9Z" />
      <path d="M10 14c.4.7 1.1 1 2 1" />
    </>
  ),
  droplet: <path d="M12 3c-3.2 4-6 7.2-6 11a6 6 0 0 0 12 0c0-3.8-2.8-7-6-11Z" />,
  edit: <path d="M13.5 6.5 17.5 10.5M4 20l4.5-1 10-10a2.8 2.8 0 0 0-4-4l-10 10L4 20Z" />,
  emergency: (
    <>
      <path d="M12 3 3 7v6c0 5 3.8 7.5 9 9 5.2-1.5 9-4 9-9V7l-9-4Z" />
      <path d="M9 9h6v6H9z" />
    </>
  ),
  info: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 11v5m0-8v.01" />
    </>
  ),
  pause: <path d="M9 7v10M15 7v10" />,
  plus: <path d="M12 5v14M5 12h14" />,
  pump: (
    <>
      <rect x="4" y="5" width="12" height="14" rx="2" />
      <path d="M8 9h4M16 9h2a2 2 0 0 1 2 2v6M8 15h4" />
    </>
  ),
  refresh: <path d="M20 7v5h-5M4 17v-5h5M6.1 8a7 7 0 0 1 11.7-1L20 12M4 12l2.2 5a7 7 0 0 0 11.7-1" />,
  schedule: (
    <>
      <rect x="3" y="5" width="18" height="16" rx="2" />
      <path d="M8 3v4M16 3v4M3 10h18M8 14h2M14 14h2M8 18h2" />
    </>
  ),
  settings: (
    <>
      <circle cx="12" cy="12" r="3" />
      <path d="M19 13.5v-3l-2.1-.7a7 7 0 0 0-.7-1.7l1-2-2.2-2.2-2 1a7 7 0 0 0-1.7-.7L10.5 2h-3l-.7 2.1a7 7 0 0 0-1.7.7l-2-1L1 6l1 2a7 7 0 0 0-.7 1.7L-1 10.5v3l2.1.7a7 7 0 0 0 .7 1.7l-1 2L3 20.1l2-1a7 7 0 0 0 1.7.7l.8 2.2h3l.7-2.1a7 7 0 0 0 1.7-.7l2 1 2.2-2.2-1-2a7 7 0 0 0 .7-1.7l2.2-.8Z" transform="translate(3 0) scale(.75)" />
    </>
  ),
  stop: <rect x="6" y="6" width="12" height="12" rx="1" />,
  trash: <path d="M5 7h14M9 7V4h6v3m2 0-1 14H8L7 7m3 4v6m4-6v6" />,
}

export function Icon({ name, size = 20, label, ...props }: IconProps) {
  return (
    <svg
      aria-hidden={label ? undefined : true}
      aria-label={label}
      fill="none"
      focusable="false"
      height={size}
      role={label ? 'img' : undefined}
      stroke="currentColor"
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth="1.8"
      viewBox="0 0 24 24"
      width={size}
      {...props}
    >
      {paths[name]}
    </svg>
  )
}
