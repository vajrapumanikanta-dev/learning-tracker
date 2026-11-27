function FieldMessages({ id, helperText, error }) {
  return (
    <>
      {helperText && !error && (
        <span className="form-field__hint" id={`${id}-hint`}>
          {helperText}
        </span>
      )}
      {error && (
        <span className="form-field__error" id={`${id}-error`}>
          {error}
        </span>
      )}
    </>
  )
}

function getDescriptionIds(id, helperText, error) {
  return [
    helperText && !error ? `${id}-hint` : null,
    error ? `${id}-error` : null,
  ]
    .filter(Boolean)
    .join(' ') || undefined
}

export function TextField({
  id,
  label,
  helperText,
  error,
  className = '',
  ...inputProps
}) {
  return (
    <div className={`form-field ${className}`.trim()}>
      <label className="form-field__label" htmlFor={id}>
        {label}
      </label>
      <input
        aria-describedby={getDescriptionIds(id, helperText, error)}
        aria-invalid={Boolean(error)}
        className="form-field__control"
        id={id}
        {...inputProps}
      />
      <FieldMessages error={error} helperText={helperText} id={id} />
    </div>
  )
}

export function SelectField({
  id,
  label,
  options,
  helperText,
  error,
  className = '',
  ...selectProps
}) {
  return (
    <div className={`form-field ${className}`.trim()}>
      <label className="form-field__label" htmlFor={id}>
        {label}
      </label>
      <select
        aria-describedby={getDescriptionIds(id, helperText, error)}
        aria-invalid={Boolean(error)}
        className="form-field__control"
        id={id}
        {...selectProps}
      >
        {options.map(({ label: optionLabel, value }) => (
          <option key={value} value={value}>
            {optionLabel}
          </option>
        ))}
      </select>
      <FieldMessages error={error} helperText={helperText} id={id} />
    </div>
  )
}
