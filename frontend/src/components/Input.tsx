import {
  useId,
  type InputHTMLAttributes,
  type SelectHTMLAttributes,
  type TextareaHTMLAttributes,
  type ReactNode,
} from 'react'

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string
  hint?: string
  error?: string
}

export function Input({ label, hint, error, id, className = '', ...rest }: InputProps) {
  const generatedId = useId()
  const fieldId = id ?? generatedId
  const descIds: string[] = []
  if (hint) descIds.push(`${fieldId}-hint`)
  if (error) descIds.push(`${fieldId}-error`)

  return (
    <div className="field">
      <label className="field-label" htmlFor={fieldId}>
        {label}
      </label>
      <input
        id={fieldId}
        className={`input ${className}`.trim()}
        aria-invalid={error ? 'true' : undefined}
        aria-describedby={descIds.length > 0 ? descIds.join(' ') : undefined}
        {...rest}
      />
      {hint && !error && (
        <span id={`${fieldId}-hint`} className="field-hint">
          {hint}
        </span>
      )}
      {error && (
        <span id={`${fieldId}-error`} className="field-error" role="alert">
          {error}
        </span>
      )}
    </div>
  )
}

export interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label: string
  hint?: string
  error?: string
  children: ReactNode
}

export function Select({ label, hint, error, id, className = '', children, ...rest }: SelectProps) {
  const generatedId = useId()
  const fieldId = id ?? generatedId
  const descIds: string[] = []
  if (hint) descIds.push(`${fieldId}-hint`)
  if (error) descIds.push(`${fieldId}-error`)

  return (
    <div className="field">
      <label className="field-label" htmlFor={fieldId}>
        {label}
      </label>
      <select
        id={fieldId}
        className={`select ${className}`.trim()}
        aria-invalid={error ? 'true' : undefined}
        aria-describedby={descIds.length > 0 ? descIds.join(' ') : undefined}
        {...rest}
      >
        {children}
      </select>
      {hint && !error && (
        <span id={`${fieldId}-hint`} className="field-hint">
          {hint}
        </span>
      )}
      {error && (
        <span id={`${fieldId}-error`} className="field-error" role="alert">
          {error}
        </span>
      )}
    </div>
  )
}

export interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label: string
  hint?: string
  error?: string
}

export function Textarea({ label, hint, error, id, className = '', ...rest }: TextareaProps) {
  const generatedId = useId()
  const fieldId = id ?? generatedId
  const descIds: string[] = []
  if (hint) descIds.push(`${fieldId}-hint`)
  if (error) descIds.push(`${fieldId}-error`)

  return (
    <div className="field">
      <label className="field-label" htmlFor={fieldId}>
        {label}
      </label>
      <textarea
        id={fieldId}
        className={`textarea ${className}`.trim()}
        aria-invalid={error ? 'true' : undefined}
        aria-describedby={descIds.length > 0 ? descIds.join(' ') : undefined}
        {...rest}
      />
      {hint && !error && (
        <span id={`${fieldId}-hint`} className="field-hint">
          {hint}
        </span>
      )}
      {error && (
        <span id={`${fieldId}-error`} className="field-error" role="alert">
          {error}
        </span>
      )}
    </div>
  )
}
