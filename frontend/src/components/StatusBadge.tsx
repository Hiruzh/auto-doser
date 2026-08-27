import type { ReactNode } from 'react'
import { Icon, type IconName } from './Icon'

export type StatusTone = 'neutral' | 'success' | 'warning' | 'danger' | 'info'

export interface StatusBadgeProps {
  children: ReactNode
  tone?: StatusTone
  icon?: IconName
  className?: string
}

export function StatusBadge({ children, tone = 'neutral', icon, className }: StatusBadgeProps) {
  return (
    <span className={['status-badge', `status-badge--${tone}`, className].filter(Boolean).join(' ')}>
      {icon ? <Icon aria-hidden="true" name={icon} size={14} /> : null}
      <span>{children}</span>
    </span>
  )
}
