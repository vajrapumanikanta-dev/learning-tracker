import { useEffect, useState } from 'react'
import { X } from 'lucide-react'
import { Button } from './ui.jsx'

function getErrorMessage(error) {
  return (
    error.response?.data?.error?.message ||
    'The change could not be saved. Check the values and try again.'
  )
}

function FieldControl({ field, value, onChange }) {
  const commonProps = {
    id: `record-${field.name}`,
    name: field.name,
    required: Boolean(field.required),
    value: value ?? '',
    onChange: (event) => onChange(field.name, event.target.value),
  }

  if (field.type === 'select') {
    return (
      <select className="form-field__control" {...commonProps}>
        {!field.required && <option value="">Select an option</option>}
        {field.options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    )
  }
  if (field.type === 'multiselect') {
    return (
      <select
        className="form-field__control form-field__control--multiple"
        id={commonProps.id}
        multiple
        name={commonProps.name}
        value={Array.isArray(value) ? value : []}
        onChange={(event) =>
          onChange(
            field.name,
            Array.from(event.target.selectedOptions, (option) => option.value),
          )
        }
      >
        {field.options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    )
  }
  if (field.type === 'textarea') {
    return (
      <textarea
        className="form-field__control form-field__control--textarea"
        {...commonProps}
        rows={3}
      />
    )
  }
  return (
    <input
      className="form-field__control"
      type={field.type || 'text'}
      {...commonProps}
    />
  )
}

export function CrudDialog({ title, fields, record, fixedPayload = {}, onSave, onClose }) {
  const [values, setValues] = useState(() =>
    Object.fromEntries(
      fields.map((field) => [
        field.name,
        record?.[field.name] ?? field.defaultValue ?? (field.type === 'multiselect' ? [] : ''),
      ]),
    ),
  )
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    function closeOnEscape(event) {
      if (event.key === 'Escape' && !saving) onClose()
    }
    window.addEventListener('keydown', closeOnEscape)
    return () => window.removeEventListener('keydown', closeOnEscape)
  }, [onClose, saving])

  function updateValue(name, value) {
    setValues((current) => ({ ...current, [name]: value }))
  }

  async function submit(event) {
    event.preventDefault()
    setError('')
    setSaving(true)
    const payload = {}
    for (const field of fields) {
      const value = values[field.name]
      if (field.type === 'number') {
        payload[field.name] = value === '' ? null : Number(value)
      } else if (field.nullable && value === '') {
        payload[field.name] = null
      } else {
        payload[field.name] = value
      }
    }
    Object.assign(payload, fixedPayload)
    try {
      await onSave(payload)
    } catch (saveError) {
      setError(getErrorMessage(saveError))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div
      className="dialog-backdrop"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !saving) onClose()
      }}
    >
      <section
        aria-labelledby="record-dialog-title"
        aria-modal="true"
        className="record-dialog"
        role="dialog"
      >
        <header className="record-dialog__header">
          <h2 id="record-dialog-title">{title}</h2>
          <button
            aria-label="Close dialog"
            className="icon-button"
            disabled={saving}
            onClick={onClose}
            type="button"
          >
            <X aria-hidden="true" size={18} />
          </button>
        </header>
        <form className="record-dialog__form" onSubmit={submit}>
          <div className="record-dialog__fields">
            {fields.map((field) => (
              <div className="form-field" key={field.name}>
                <label className="form-field__label" htmlFor={`record-${field.name}`}>
                  {field.label}
                </label>
                <FieldControl
                  field={field}
                  onChange={updateValue}
                  value={values[field.name]}
                />
                {field.help && <span className="form-field__hint">{field.help}</span>}
              </div>
            ))}
          </div>
          {error && <p className="inline-error" role="alert">{error}</p>}
          <div className="record-dialog__actions">
            <Button disabled={saving} onClick={onClose} type="button" variant="secondary">
              Cancel
            </Button>
            <Button disabled={saving} type="submit">
              {saving ? 'Saving...' : 'Save changes'}
            </Button>
          </div>
        </form>
      </section>
    </div>
  )
}

export function ConfirmDialog({ title, message, onConfirm, onClose }) {
  const [error, setError] = useState('')
  const [deleting, setDeleting] = useState(false)

  async function confirm() {
    setError('')
    setDeleting(true)
    try {
      await onConfirm()
    } catch (deleteError) {
      setError(getErrorMessage(deleteError))
    } finally {
      setDeleting(false)
    }
  }

  return (
    <div className="dialog-backdrop">
      <section
        aria-labelledby="confirm-dialog-title"
        aria-modal="true"
        className="record-dialog record-dialog--confirm"
        role="alertdialog"
      >
        <h2 id="confirm-dialog-title">{title}</h2>
        <p>{message}</p>
        {error && <p className="inline-error" role="alert">{error}</p>}
        <div className="record-dialog__actions">
          <Button disabled={deleting} onClick={onClose} variant="secondary">
            Cancel
          </Button>
          <Button disabled={deleting} onClick={confirm} variant="danger">
            {deleting ? 'Deleting...' : 'Delete'}
          </Button>
        </div>
      </section>
    </div>
  )
}

export default CrudDialog
