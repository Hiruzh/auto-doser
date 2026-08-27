import { useEffect, useId, useRef, type ReactNode, type RefObject } from 'react'
import { Icon } from './Icon'

export interface DialogProps {
  open: boolean
  onClose: () => void
  title: string
  children: ReactNode
  description?: ReactNode
  footer?: ReactNode
  closeLabel?: string
  initialFocusRef?: RefObject<HTMLElement | null>
  preventClose?: boolean
  className?: string
}

export function Dialog({
  open,
  onClose,
  title,
  children,
  description,
  footer,
  closeLabel = 'Close dialog',
  initialFocusRef,
  preventClose = false,
  className,
}: DialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const titleId = useId()
  const descriptionId = useId()

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return

    if (open && !dialog.open) {
      dialog.showModal()
      requestAnimationFrame(() => initialFocusRef?.current?.focus())
    } else if (!open && dialog.open) {
      dialog.close()
    }
  }, [initialFocusRef, open])

  return (
    <dialog
      aria-describedby={description ? descriptionId : undefined}
      aria-labelledby={titleId}
      className={['dialog', className].filter(Boolean).join(' ')}
      onCancel={(event) => {
        event.preventDefault()
        if (!preventClose) onClose()
      }}
      onClick={(event) => {
        if (!preventClose && event.target === event.currentTarget) onClose()
      }}
      onClose={() => {
        if (open && !preventClose) onClose()
      }}
      ref={dialogRef}
    >
      <div className="dialog__surface">
        <header className="dialog__header">
          <div>
            <h2 className="dialog__title" id={titleId}>{title}</h2>
            {description ? <div className="dialog__description" id={descriptionId}>{description}</div> : null}
          </div>
          {!preventClose ? (
            <button aria-label={closeLabel} className="dialog__close" onClick={onClose} type="button">
              <Icon name="close" />
            </button>
          ) : null}
        </header>
        <div className="dialog__body">{children}</div>
        {footer ? <footer className="dialog__footer">{footer}</footer> : null}
      </div>
    </dialog>
  )
}
