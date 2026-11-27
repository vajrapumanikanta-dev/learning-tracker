import { ExternalLink, Pencil, Trash2 } from 'lucide-react'
import CrudDialog, { ConfirmDialog } from '../components/CrudDialog.jsx'
import { Badge, Button, Card, EmptyState, LoadingIndicator } from '../components/ui.jsx'
import { titleCase } from './LearningManagementUtils.js'

export function PageHeading({ eyebrow = 'Learning workspace', title, description, children }) {
  return (
    <header className="page-heading learning-page-heading">
      <div>
        <p className="eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        <p className="page-heading__description">{description}</p>
      </div>
      {children && <div className="learning-page-heading__actions">{children}</div>}
    </header>
  )
}

export function ProgressBar({ value, label }) {
  const bounded = Math.max(0, Math.min(100, value || 0))
  return (
    <div
      aria-label={label}
      aria-valuemax={100}
      aria-valuemin={0}
      aria-valuenow={bounded}
      className="progress-bar learning-progress"
      role="progressbar"
    >
      <span style={{ width: `${bounded}%` }} />
    </div>
  )
}

export function StatusBadge({ value }) {
  const variant = value === 'completed' ? 'green' : value === 'in_progress' ? 'blue' : 'neutral'
  return <Badge className="learning-status" variant={variant}>{titleCase(value)}</Badge>
}

export function ActionButtons({ onEdit, onDelete }) {
  return (
    <div className="learning-actions">
      <button aria-label="Edit" className="icon-button" onClick={onEdit} type="button">
        <Pencil aria-hidden="true" size={16} />
      </button>
      <button aria-label="Delete" className="icon-button learning-actions__delete" onClick={onDelete} type="button">
        <Trash2 aria-hidden="true" size={16} />
      </button>
    </div>
  )
}

export function LoadState({ status, error, retry, children }) {
  if (status === 'loading') {
    return <Card className="learning-state"><LoadingIndicator label="Loading learning data" /></Card>
  }
  if (status === 'error') {
    return (
      <Card className="learning-state" role="alert">
        <EmptyState
          title="Learning data could not be loaded"
          description={error}
          action={<Button onClick={retry} variant="secondary">Try again</Button>}
        />
      </Card>
    )
  }
  return children
}

export function DialogLayer({ dialog, confirmation, onSave, onClose, onDelete }) {
  return (
    <>
      {dialog && (
        <CrudDialog
          fields={dialog.fields}
          fixedPayload={dialog.fixedPayload}
          onClose={onClose}
          onSave={onSave}
          record={dialog.record}
          title={`${dialog.record ? 'Edit' : 'Add'} ${dialog.label}`}
        />
      )}
      {confirmation && (
        <ConfirmDialog
          title={`Delete ${confirmation.label}?`}
          message={`This removes "${confirmation.name}" only if it has no linked learning records. A conflict will explain what must be handled first.`}
          onClose={onClose}
          onConfirm={onDelete}
        />
      )}
    </>
  )
}

export function Pagination({ result, onPageChange }) {
  if (!result || result.pages <= 1) return null
  return (
    <div className="learning-pagination">
      <span>{result.total} records</span>
      <div>
        <Button
          disabled={result.page <= 1}
          onClick={() => onPageChange(result.page - 1)}
          size="small"
          variant="secondary"
        >
          Previous
        </Button>
        <span>Page {result.page} of {result.pages}</span>
        <Button
          disabled={result.page >= result.pages}
          onClick={() => onPageChange(result.page + 1)}
          size="small"
          variant="secondary"
        >
          Next
        </Button>
      </div>
    </div>
  )
}

export function ResourceList({ resources, onEdit, onDelete }) {
  if (!resources.length) return <p className="learning-muted">No learning resources added yet.</p>
  return (
    <div className="resource-list">
      {resources.map((resource) => (
        <Card className="resource-card" key={resource.id}>
          <div>
            <a href={resource.url} rel="noreferrer" target="_blank">
              {resource.title} <ExternalLink aria-hidden="true" size={14} />
            </a>
            <div className="resource-card__meta">
              <Badge>{titleCase(resource.resource_type)}</Badge>
              {resource.description && <span>{resource.description}</span>}
            </div>
          </div>
          <div className="learning-actions">
            <button aria-label={`Edit ${resource.title}`} className="icon-button" onClick={() => onEdit(resource)} type="button">
              <Pencil aria-hidden="true" size={16} />
            </button>
            <button aria-label={`Delete ${resource.title}`} className="icon-button learning-actions__delete" onClick={() => onDelete(resource)} type="button">
              <Trash2 aria-hidden="true" size={16} />
            </button>
          </div>
        </Card>
      ))}
    </div>
  )
}
