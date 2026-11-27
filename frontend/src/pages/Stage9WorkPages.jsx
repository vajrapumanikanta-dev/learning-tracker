import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  ArrowLeft,
  CalendarDays,
  Check,
  Clock3,
  Pencil,
  Plus,
  Search,
  Trash2,
} from 'lucide-react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { learningApi } from '../api/roadmap.js'
import { assignmentApi, revisionApi } from '../api/workModules.js'
import { Badge, Button, Card, EmptyState, LoadingIndicator, PageContainer } from '../components/ui.jsx'
import { PageHeading, Pagination } from './LearningManagementShared.jsx'

const priorities = ['low', 'medium', 'high']
const revisionStatuses = ['pending', 'completed', 'skipped']
const assignmentStatuses = ['not_started', 'in_progress', 'completed', 'on_hold']

function localDate(value = new Date()) {
  const year = value.getFullYear()
  const month = String(value.getMonth() + 1).padStart(2, '0')
  const day = String(value.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function label(value) {
  return String(value || '')
    .split('_')
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(' ')
}

function formatDate(value) {
  if (!value) return 'No date set'
  return new Date(`${value}T12:00:00`).toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  })
}

function errorMessage(error) {
  return (
    error.response?.data?.error?.message ||
    error.response?.data?.detail ||
    'The request could not be completed. Check the values and try again.'
  )
}

async function loadWorkOptions(signal) {
  const [subjectResult, topicResult] = await Promise.all([
    learningApi.subjects.list({ page_size: 100 }, signal),
    learningApi.topics.list({ page_size: 100 }, signal),
  ])
  return { subjects: subjectResult.items, topics: topicResult.items }
}

function WorkRecordDialog({ type, record, subjects, topics, onClose, onSave }) {
  const isRevision = type === 'revision'
  const statuses = isRevision ? revisionStatuses : assignmentStatuses
  const [values, setValues] = useState(() => ({
    title: record?.title || '',
    subject_id: record?.subject_id || '',
    topic_id: record?.topic_id || '',
    scheduled_date: record?.scheduled_date || localDate(),
    scheduled_time: record?.scheduled_time?.slice(0, 5) || '',
    assigned_date: record?.assigned_date || '',
    due_date: record?.due_date || '',
    priority: record?.priority || 'medium',
    status: record?.status || (isRevision ? 'pending' : 'not_started'),
    description: record?.description || '',
    notes: record?.notes || '',
    estimated_minutes: record?.estimated_minutes ?? '',
    actual_minutes: record?.actual_minutes ?? '',
    understanding_level: record?.understanding_level ?? '',
  }))
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const filteredTopics = topics.filter((topic) => topic.subject_id === values.subject_id)

  function update(name, value) {
    setValues((current) => ({
      ...current,
      [name]: value,
      ...(name === 'subject_id' ? { topic_id: '' } : {}),
    }))
  }

  function input(name, title, type = 'text', options = {}) {
    return (
      <div className="form-field" key={name}>
        <label className="form-field__label" htmlFor={`stage9-${name}`}>{title}</label>
        {type === 'select' ? (
          <select
            className="form-field__control"
            id={`stage9-${name}`}
            onChange={(event) => update(name, event.target.value)}
            required={options.required}
            value={values[name]}
          >
            {!options.required && <option value="">Not specified</option>}
            {options.items.map((item) => (
              <option key={item.value} value={item.value}>{item.label}</option>
            ))}
          </select>
        ) : type === 'textarea' ? (
          <textarea
            className="form-field__control form-field__control--textarea"
            id={`stage9-${name}`}
            onChange={(event) => update(name, event.target.value)}
            rows={3}
            value={values[name]}
          />
        ) : (
          <input
            className="form-field__control"
            id={`stage9-${name}`}
            max={options.max}
            min={options.min}
            onChange={(event) => update(name, event.target.value)}
            required={options.required}
            type={type}
            value={values[name]}
          />
        )}
      </div>
    )
  }

  async function submit(event) {
    event.preventDefault()
    setError('')
    setSaving(true)
    const payload = {
      title: values.title.trim(),
      subject_id: values.subject_id,
      topic_id: values.topic_id || null,
      priority: values.priority,
      status: values.status,
      notes: values.notes || null,
    }
    if (isRevision) {
      Object.assign(payload, {
        scheduled_date: values.scheduled_date,
        scheduled_time: values.scheduled_time || null,
        understanding_level:
          values.understanding_level === '' ? null : Number(values.understanding_level),
      })
    } else {
      Object.assign(payload, {
        description: values.description || null,
        assigned_date: values.assigned_date || null,
        due_date: values.due_date || null,
        estimated_minutes:
          values.estimated_minutes === '' ? null : Number(values.estimated_minutes),
        actual_minutes: values.actual_minutes === '' ? null : Number(values.actual_minutes),
      })
    }
    try {
      await onSave(payload)
    } catch (saveError) {
      setError(errorMessage(saveError))
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="dialog-backdrop">
      <section
        aria-labelledby="stage9-dialog-title"
        aria-modal="true"
        className="record-dialog stage9-dialog"
        role="dialog"
      >
        <header className="record-dialog__header">
          <h2 id="stage9-dialog-title">
            {record ? 'Edit' : 'Add'} {isRevision ? 'revision' : 'assignment'}
          </h2>
          <button
            aria-label="Close dialog"
            className="icon-button"
            disabled={saving}
            onClick={onClose}
            type="button"
          >
            ×
          </button>
        </header>
        <form className="record-dialog__form" onSubmit={submit}>
          <div className="record-dialog__fields">
            {input('title', `${isRevision ? 'Revision' : 'Assignment'} title`, 'text', { required: true })}
            <div className="form-field">
              <label className="form-field__label" htmlFor="stage9-subject">Subject</label>
              <select
                className="form-field__control"
                id="stage9-subject"
                onChange={(event) => update('subject_id', event.target.value)}
                required
                value={values.subject_id}
              >
                <option value="">Select a subject</option>
                {subjects.map((subject) => (
                  <option key={subject.id} value={subject.id}>{subject.name}</option>
                ))}
              </select>
            </div>
            <div className="form-field">
              <label className="form-field__label" htmlFor="stage9-topic">Topic (optional)</label>
              <select
                className="form-field__control"
                disabled={!values.subject_id}
                id="stage9-topic"
                onChange={(event) => update('topic_id', event.target.value)}
                value={values.topic_id}
              >
                <option value="">No specific topic</option>
                {filteredTopics.map((topic) => (
                  <option key={topic.id} value={topic.id}>{topic.name}</option>
                ))}
              </select>
            </div>
            {isRevision ? (
              <>
                {input('scheduled_date', 'Scheduled date', 'date', { required: true })}
                {input('scheduled_time', 'Scheduled time', 'time')}
                {input('understanding_level', 'Understanding (1-5)', 'number', { min: 1, max: 5 })}
              </>
            ) : (
              <>
                {input('assigned_date', 'Assigned date', 'date')}
                {input('due_date', 'Due date', 'date')}
                {input('estimated_minutes', 'Estimated minutes', 'number', { min: 0 })}
                {input('actual_minutes', 'Actual minutes', 'number', { min: 0 })}
                {input('description', 'Description', 'textarea')}
              </>
            )}
            {input('priority', 'Priority', 'select', {
              required: true,
              items: priorities.map((value) => ({ value, label: label(value) })),
            })}
            {input('status', 'Status', 'select', {
              required: true,
              items: statuses.map((value) => ({ value, label: label(value) })),
            })}
            {input('notes', 'Notes', 'textarea')}
          </div>
          {error && <p className="form-error" role="alert">{error}</p>}
          <footer className="record-dialog__actions">
            <Button disabled={saving} onClick={onClose} variant="secondary">Cancel</Button>
            <Button disabled={saving} type="submit">{saving ? 'Saving...' : 'Save'}</Button>
          </footer>
        </form>
      </section>
    </div>
  )
}

function ConfirmDelete({ title, onClose, onConfirm, error }) {
  return (
    <div className="dialog-backdrop">
      <section aria-labelledby="stage9-delete-title" aria-modal="true" className="record-dialog record-dialog--confirm" role="dialog">
        <h2 id="stage9-delete-title">Delete {title}?</h2>
        <p>This action cannot be undone. Related learning history is not deleted.</p>
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="record-dialog__actions">
          <Button onClick={onClose} variant="secondary">Cancel</Button>
          <Button className="stage9-danger-button" onClick={onConfirm} variant="primary">Delete</Button>
        </div>
      </section>
    </div>
  )
}

function bucketOptions(type) {
  return type === 'revision'
    ? [
        ['all', 'All revisions'],
        ['upcoming', 'Upcoming'],
        ['overdue', 'Overdue'],
        ['completed', 'Completed history'],
        ['skipped', 'Skipped'],
      ]
    : [
        ['all', 'All assignments'],
        ['upcoming', 'Upcoming deadlines'],
        ['overdue', 'Overdue'],
        ['completed', 'Completed history'],
      ]
}

function summaryItems(type, summary) {
  if (!summary) return []
  return type === 'revision'
    ? [
        ['Pending', summary.pending_count],
        ['Upcoming', summary.upcoming_count],
        ['Overdue', summary.overdue_count],
        ['Completed', summary.completed_count],
        ['Skipped', summary.skipped_count],
      ]
    : [
        ['Not started', summary.not_started_count],
        ['In progress', summary.in_progress_count],
        ['On hold', summary.on_hold_count],
        ['Upcoming', summary.upcoming_count],
        ['Overdue', summary.overdue_count],
        ['Completed', summary.completed_count],
      ]
}

function statusVariant(value) {
  if (value === 'completed') return 'green'
  if (value === 'in_progress' || value === 'pending') return 'blue'
  if (value === 'skipped' || value === 'on_hold') return 'amber'
  return 'neutral'
}

function RecordActions({ record, onEdit, onDelete, onComplete, type }) {
  const canComplete = type === 'revision'
    ? record.status === 'pending'
    : !['completed', 'submitted'].includes(record.status)
  return (
    <div className="stage9-record__actions">
      {canComplete && (
        <button
          aria-label={`Mark ${record.title} completed`}
          className="icon-button"
          onClick={() => onComplete(record)}
          title="Mark completed"
          type="button"
        >
          <Check aria-hidden="true" size={16} />
        </button>
      )}
      <button aria-label={`Edit ${record.title}`} className="icon-button" onClick={() => onEdit(record)} type="button">
        <Pencil aria-hidden="true" size={16} />
      </button>
      <button aria-label={`Delete ${record.title}`} className="icon-button learning-actions__delete" onClick={() => onDelete(record)} type="button">
        <Trash2 aria-hidden="true" size={16} />
      </button>
    </div>
  )
}

function WorkManagementPage({ type, detail = false }) {
  const isRevision = type === 'revision'
  const api = isRevision ? revisionApi : assignmentApi
  const { revisionId, assignmentId } = useParams()
  const detailId = revisionId || assignmentId
  const [searchParams, setSearchParams] = useSearchParams()
  const navigate = useNavigate()
  const [result, setResult] = useState({ items: [], total: 0, page: 1, page_size: 20, pages: 0 })
  const [record, setRecord] = useState(null)
  const [summary, setSummary] = useState(null)
  const [options, setOptions] = useState({ subjects: [], topics: [] })
  const [filters, setFilters] = useState({
    bucket: 'all',
    search: '',
    subject_id: '',
    topic_id: '',
    status: '',
    priority: '',
    date_from: '',
    date_to: '',
    sort: 'due_date',
  })
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [dialogRecord, setDialogRecord] = useState(null)
  const [dialogOpen, setDialogOpen] = useState(false)
  const [deleteRecord, setDeleteRecord] = useState(null)
  const [deleteError, setDeleteError] = useState('')

  const load = useCallback(async (signal) => {
    setLoading(true)
    setError('')
    try {
      if (detail && detailId) {
        const [loadedRecord, loadedSummary] = await Promise.all([
          api.get(detailId, signal),
          api.summary(signal),
        ])
        setRecord(loadedRecord)
        setSummary(loadedSummary)
      } else {
        const params = {
          page,
          page_size: result.page_size || 20,
          bucket: filters.bucket,
          search: filters.search || undefined,
          subject_id: filters.subject_id || undefined,
          topic_id: filters.topic_id || undefined,
          status: filters.status || undefined,
          priority: filters.priority || undefined,
          date_from: filters.date_from || undefined,
          date_to: filters.date_to || undefined,
          sort: filters.sort,
        }
        const [loadedResult, loadedSummary] = await Promise.all([
          api.list(params, signal),
          api.summary(signal),
        ])
        setResult(loadedResult)
        setSummary(loadedSummary)
      }
    } catch (loadError) {
      if (loadError.name !== 'CanceledError') setError(errorMessage(loadError))
    } finally {
      if (!signal?.aborted) setLoading(false)
    }
  }, [api, detail, detailId, filters, page, result.page_size])

  useEffect(() => {
    const controller = new AbortController()
    const request = window.setTimeout(() => load(controller.signal), 0)
    return () => {
      window.clearTimeout(request)
      controller.abort()
    }
  }, [load])

  useEffect(() => {
    const controller = new AbortController()
    loadWorkOptions(controller.signal)
      .then(setOptions)
      .catch((loadError) => {
        if (loadError.name !== 'CanceledError') setError(errorMessage(loadError))
      })
    return () => controller.abort()
  }, [])

  useEffect(() => {
    if (searchParams.get('new') === '1') {
      const request = window.setTimeout(() => {
        setDialogRecord(null)
        setDialogOpen(true)
        searchParams.delete('new')
        setSearchParams(searchParams, { replace: true })
      }, 0)
      return () => window.clearTimeout(request)
    }
    return undefined
  }, [searchParams, setSearchParams])

  const filteredTopics = useMemo(
    () => options.topics.filter((topic) => !filters.subject_id || topic.subject_id === filters.subject_id),
    [filters.subject_id, options.topics],
  )

  async function save(payload) {
    if (dialogRecord) await api.update(dialogRecord.id, payload)
    else await api.create(payload)
    setDialogOpen(false)
    setDialogRecord(null)
    await load()
  }

  async function remove() {
    if (!deleteRecord) return
    setDeleteError('')
    try {
      await api.remove(deleteRecord.id)
      setDeleteRecord(null)
      if (detail) navigate(isRevision ? '/revisions' : '/assignments')
      else await load()
    } catch (removeError) {
      setDeleteError(errorMessage(removeError))
    }
  }

  async function complete(item) {
    const status = isRevision ? 'completed' : 'completed'
    try {
      await api.update(item.id, { status })
      await load()
    } catch (updateError) {
      setError(errorMessage(updateError))
    }
  }

  function edit(item) {
    setDialogRecord(item)
    setDialogOpen(true)
  }

  function setFilter(name, value) {
    setPage(1)
    setFilters((current) => ({
      ...current,
      [name]: value,
      ...(name === 'subject_id' ? { topic_id: '' } : {}),
    }))
  }

  const title = isRevision ? 'Revisions' : 'Assignments'
  const recordType = isRevision ? 'revision' : 'assignment'
  const items = detail && record ? [record] : result.items
  const selectedSubject = options.subjects.find((subject) => subject.id === record?.subject_id)
  const detailTitle = record?.title || `${title.slice(0, -1)} details`

  return (
    <PageContainer className="stage9-page">
      <PageHeading
        title={detail ? detailTitle : title}
        description={
          detail
            ? `Review and update this ${recordType}.`
            : isRevision
              ? 'Plan and review upcoming learning revisions without changing syllabus progress.'
              : 'Track assignment deadlines and completion independently from topic progress.'
        }
      >
        <Button
          icon={Plus}
          onClick={() => {
            setDialogRecord(null)
            setDialogOpen(true)
          }}
        >
          Add {recordType}
        </Button>
      </PageHeading>

      {detail && (
        <Button as={Link} className="stage9-back-link" icon={ArrowLeft} to={isRevision ? '/revisions' : '/assignments'} variant="secondary">
          Back to {title.toLowerCase()}
        </Button>
      )}

      {summary && (
        <div className="stage9-summary-grid">
          {summaryItems(type, summary).map(([name, value]) => (
            <Card className="stage9-summary-card" key={name}>
              <span>{name}</span>
              <strong>{value}</strong>
            </Card>
          ))}
        </div>
      )}

      {!detail && (
        <>
          <div className="stage9-bucket-tabs" aria-label={`${title} views`}>
            {bucketOptions(type).map(([value, name]) => (
              <button
                aria-pressed={filters.bucket === value}
                className={filters.bucket === value ? 'stage9-bucket-tab stage9-bucket-tab--active' : 'stage9-bucket-tab'}
                key={value}
                onClick={() => setFilter('bucket', value)}
                type="button"
              >
                {name}
              </button>
            ))}
          </div>
          <Card className="stage9-filter-card">
            <div className="stage9-filters">
              <label className="stage9-search">
                <Search aria-hidden="true" size={16} />
                <span className="visually-hidden">Search {title.toLowerCase()}</span>
                <input
                  onChange={(event) => setFilter('search', event.target.value)}
                  placeholder="Search title or notes"
                  value={filters.search}
                />
              </label>
              <label className="stage9-filter">
                <span>Subject</span>
                <select onChange={(event) => setFilter('subject_id', event.target.value)} value={filters.subject_id}>
                  <option value="">All subjects</option>
                  {options.subjects.map((subject) => <option key={subject.id} value={subject.id}>{subject.name}</option>)}
                </select>
              </label>
              <label className="stage9-filter">
                <span>Topic</span>
                <select onChange={(event) => setFilter('topic_id', event.target.value)} value={filters.topic_id}>
                  <option value="">All topics</option>
                  {filteredTopics.map((topic) => <option key={topic.id} value={topic.id}>{topic.name}</option>)}
                </select>
              </label>
              <label className="stage9-filter">
                <span>Priority</span>
                <select onChange={(event) => setFilter('priority', event.target.value)} value={filters.priority}>
                  <option value="">All priorities</option>
                  {priorities.map((value) => <option key={value} value={value}>{label(value)}</option>)}
                </select>
              </label>
              <label className="stage9-filter">
                <span>Status</span>
                <select onChange={(event) => setFilter('status', event.target.value)} value={filters.status}>
                  <option value="">All statuses</option>
                  {(isRevision ? revisionStatuses : assignmentStatuses).map((value) => (
                    <option key={value} value={value}>{label(value)}</option>
                  ))}
                </select>
              </label>
              <label className="stage9-filter">
                <span>{isRevision ? 'Scheduled from' : 'Due from'}</span>
                <input onChange={(event) => setFilter('date_from', event.target.value)} type="date" value={filters.date_from} />
              </label>
              <label className="stage9-filter">
                <span>{isRevision ? 'Scheduled to' : 'Due to'}</span>
                <input onChange={(event) => setFilter('date_to', event.target.value)} type="date" value={filters.date_to} />
              </label>
              {!isRevision && (
                <label className="stage9-filter">
                  <span>Sort by</span>
                  <select onChange={(event) => setFilter('sort', event.target.value)} value={filters.sort}>
                    <option value="due_date">Due date</option>
                    <option value="priority">Priority</option>
                    <option value="created">Created date</option>
                  </select>
                </label>
              )}
            </div>
          </Card>
        </>
      )}

      {loading ? (
        <Card className="learning-state"><LoadingIndicator label={`Loading ${title.toLowerCase()}`} /></Card>
      ) : error ? (
        <Card className="learning-state" role="alert">
          <EmptyState
            title={`${title} could not be loaded`}
            description={error}
            action={<Button onClick={() => load()} variant="secondary">Try again</Button>}
          />
        </Card>
      ) : items.length === 0 ? (
        <Card className="learning-state">
          <EmptyState
            icon={CalendarDays}
            title={detail ? `${title.slice(0, -1)} not found` : `No ${title.toLowerCase()} yet`}
            description={
              detail
                ? 'This record may have been removed.'
                : `Create your first ${recordType} to keep deadlines and learning reviews organized.`
            }
            action={!detail && (
              <Button icon={Plus} onClick={() => setDialogOpen(true)}>Add {recordType}</Button>
            )}
          />
        </Card>
      ) : (
        <div className={detail ? 'stage9-detail-layout' : 'stage9-record-list'}>
          {items.map((item) => (
            <Card className="stage9-record-card" key={item.id}>
              <div className="stage9-record__top">
                <div>
                  {detail ? (
                    <h2>{item.title}</h2>
                  ) : (
                    <Link className="stage9-record__title" to={`/${isRevision ? 'revisions' : 'assignments'}/${item.id}`}>
                      {item.title}
                    </Link>
                  )}
                  <p>{item.subject_name}{item.topic_name ? ` · ${item.topic_name}` : ''}</p>
                </div>
                <Badge variant={statusVariant(item.status)}>{label(item.status)}</Badge>
              </div>
              <div className="stage9-record__meta">
                <span><CalendarDays aria-hidden="true" size={15} />{formatDate(isRevision ? item.scheduled_date : item.due_date)}</span>
                {isRevision && item.scheduled_time && <span><Clock3 aria-hidden="true" size={15} />{item.scheduled_time.slice(0, 5)}</span>}
                <Badge variant={item.priority === 'high' ? 'amber' : 'neutral'}>{label(item.priority)} priority</Badge>
                {item.estimated_minutes != null && <span>Estimate {item.estimated_minutes} min</span>}
                {item.actual_minutes != null && <span>Actual {item.actual_minutes} min</span>}
              </div>
              {detail && (
                <div className="stage9-record__details">
                  {item.description && <p>{item.description}</p>}
                  {item.notes && <p><strong>Notes:</strong> {item.notes}</p>}
                  {item.assigned_date && <p><strong>Assigned:</strong> {formatDate(item.assigned_date)}</p>}
                  {item.completed_at && <p><strong>Completed:</strong> {new Date(item.completed_at).toLocaleString()}</p>}
                  {selectedSubject && <p><strong>Subject:</strong> {selectedSubject.name}</p>}
                </div>
              )}
              <RecordActions
                onComplete={complete}
                onDelete={setDeleteRecord}
                onEdit={edit}
                record={item}
                type={type}
              />
            </Card>
          ))}
        </div>
      )}

      {!detail && !loading && !error && <Pagination result={result} onPageChange={setPage} />}
      {dialogOpen && (
        <WorkRecordDialog
          key={dialogRecord?.id || `new-${type}`}
          onClose={() => {
            setDialogOpen(false)
            setDialogRecord(null)
          }}
          onSave={save}
          record={dialogRecord}
          subjects={options.subjects}
          topics={options.topics}
          type={type}
        />
      )}
      {deleteRecord && (
        <ConfirmDelete
          error={deleteError}
          onClose={() => {
            setDeleteRecord(null)
            setDeleteError('')
          }}
          onConfirm={remove}
          title={deleteRecord.title}
        />
      )}
    </PageContainer>
  )
}

export function RevisionsPage() {
  return <WorkManagementPage type="revision" />
}

export function RevisionDetailsPage() {
  return <WorkManagementPage detail type="revision" />
}

export function AssignmentsPage() {
  return <WorkManagementPage type="assignment" />
}

export function AssignmentDetailsPage() {
  return <WorkManagementPage detail type="assignment" />
}
