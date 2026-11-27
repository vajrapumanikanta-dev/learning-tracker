import { useCallback, useEffect, useRef, useState } from 'react'
import {
  ArrowLeft,
  BookOpen,
  CalendarDays,
  Clock3,
  History,
  Pause,
  Pencil,
  Play,
  Plus,
  Search,
  Square,
  Timer,
  Trash2,
} from 'lucide-react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { learningApi } from '../api/roadmap.js'
import { studySessionApi } from '../api/studySessions.js'
import { Badge, Button, Card, EmptyState, PageContainer } from '../components/ui.jsx'
import { activityOptions, difficultyOptions } from '../data/studySessions.js'
import useLearningData from '../hooks/useLearningData.js'
import { LoadState, PageHeading, Pagination } from './LearningManagementShared.jsx'

const TIMER_STORAGE_KEY = 'learning-tracker-study-timer-v1'

function localDate(value = new Date()) {
  const year = value.getFullYear()
  const month = String(value.getMonth() + 1).padStart(2, '0')
  const day = String(value.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function formatMinutes(minutes) {
  const total = Number(minutes || 0)
  if (total < 60) return `${total} min`
  const hours = Math.floor(total / 60)
  const remainder = total % 60
  return remainder ? `${hours} hr ${remainder} min` : `${hours} hr`
}

function formatElapsed(seconds) {
  const total = Math.max(0, Math.floor(seconds))
  const hours = String(Math.floor(total / 3600)).padStart(2, '0')
  const minutes = String(Math.floor((total % 3600) / 60)).padStart(2, '0')
  const remainder = String(total % 60).padStart(2, '0')
  return `${hours}:${minutes}:${remainder}`
}

function activityLabel(value) {
  return activityOptions.find((option) => option.value === value)?.label || value
}

function errorMessage(error) {
  return (
    error.response?.data?.error?.message ||
    'The request could not be completed. Check the values and try again.'
  )
}

async function loadOptions(signal) {
  const [subjects, topics] = await Promise.all([
    learningApi.subjects.list({ page_size: 100 }, signal),
    learningApi.topics.list({ page_size: 100 }, signal),
  ])
  return { subjects: subjects.items, topics: topics.items }
}

function StudySessionDialog({ record, subjects, topics, onSave, onClose }) {
  const [values, setValues] = useState(() => ({
    subject_id: record?.subject_id || '',
    topic_id: record?.topic_id || '',
    title: record?.title || '',
    activity_type: record?.activity_type || 'theory',
    study_date: record?.study_date || localDate(),
    start_time: record?.start_time?.slice(0, 5) || '',
    end_time: record?.end_time?.slice(0, 5) || '',
    planned_minutes: record?.planned_minutes ?? 0,
    actual_minutes: record?.actual_minutes ?? 0,
    notes: record?.notes || '',
    difficulty: record?.difficulty || '',
    productivity: record?.productivity ?? '',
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

  async function submit(event) {
    event.preventDefault()
    setError('')
    setSaving(true)
    const payload = {
      ...values,
      topic_id: values.topic_id || null,
      start_time: values.start_time || null,
      end_time: values.end_time || null,
      planned_minutes: Number(values.planned_minutes),
      actual_minutes: Number(values.actual_minutes),
      notes: values.notes || null,
      difficulty: values.difficulty || null,
      productivity: values.productivity === '' ? null : Number(values.productivity),
    }
    try {
      await onSave(payload)
    } catch (saveError) {
      setError(errorMessage(saveError))
    } finally {
      setSaving(false)
    }
  }

  const field = (name, label, type = 'text', options = {}) => (
    <div className="form-field" key={name}>
      <label className="form-field__label" htmlFor={`study-${name}`}>{label}</label>
      {type === 'select' ? (
        <select
          className="form-field__control"
          id={`study-${name}`}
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
          id={`study-${name}`}
          onChange={(event) => update(name, event.target.value)}
          rows={3}
          value={values[name]}
        />
      ) : (
        <input
          className="form-field__control"
          id={`study-${name}`}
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

  return (
    <div className="dialog-backdrop">
      <section aria-labelledby="study-dialog-title" aria-modal="true" className="record-dialog study-session-dialog" role="dialog">
        <header className="record-dialog__header">
          <h2 id="study-dialog-title">{record ? 'Edit study session' : 'Add study session'}</h2>
          <button aria-label="Close dialog" className="icon-button" disabled={saving} onClick={onClose} type="button">×</button>
        </header>
        <form className="record-dialog__form" onSubmit={submit}>
          <div className="record-dialog__fields">
            {field('title', 'Session title', 'text', { required: true })}
            <div className="form-field">
              <label className="form-field__label" htmlFor="study-subject">Subject</label>
              <select
                className="form-field__control"
                id="study-subject"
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
              <label className="form-field__label" htmlFor="study-topic">Topic (optional)</label>
              <select
                className="form-field__control"
                disabled={!values.subject_id}
                id="study-topic"
                onChange={(event) => update('topic_id', event.target.value)}
                value={values.topic_id}
              >
                <option value="">No specific topic</option>
                {filteredTopics.map((topic) => (
                  <option key={topic.id} value={topic.id}>{topic.name}</option>
                ))}
              </select>
            </div>
            {field('activity_type', 'Activity type', 'select', { required: true, items: activityOptions })}
            {field('study_date', 'Study date', 'date', { required: true })}
            {field('start_time', 'Start time', 'time')}
            {field('end_time', 'End time', 'time')}
            {field('planned_minutes', 'Planned minutes', 'number', { min: 0, max: 1440 })}
            {field('actual_minutes', 'Actual minutes', 'number', { min: 0, max: 1440 })}
            {field('difficulty', 'Difficulty', 'select', { items: difficultyOptions })}
            {field('productivity', 'Productivity (1-5)', 'number', { min: 1, max: 5 })}
            {field('notes', 'Learning notes', 'textarea')}
          </div>
          {error && <p className="inline-error" role="alert">{error}</p>}
          <div className="record-dialog__actions">
            <Button disabled={saving} onClick={onClose} type="button" variant="secondary">Cancel</Button>
            <Button disabled={saving || subjects.length === 0} type="submit">{saving ? 'Saving...' : 'Save session'}</Button>
          </div>
        </form>
      </section>
    </div>
  )
}

function DeleteSessionDialog({ session, onDelete, onClose }) {
  const [error, setError] = useState('')
  const [deleting, setDeleting] = useState(false)

  async function confirm() {
    setDeleting(true)
    setError('')
    try {
      await onDelete()
    } catch (deleteError) {
      setError(errorMessage(deleteError))
    } finally {
      setDeleting(false)
    }
  }

  return (
    <div className="dialog-backdrop">
      <section aria-labelledby="study-delete-title" aria-modal="true" className="record-dialog record-dialog--confirm" role="alertdialog">
        <h2 id="study-delete-title">Delete study session?</h2>
        <p>This permanently removes “{session.title}” from your study history.</p>
        {error && <p className="inline-error" role="alert">{error}</p>}
        <div className="record-dialog__actions">
          <Button disabled={deleting} onClick={onClose} variant="secondary">Cancel</Button>
          <Button disabled={deleting} onClick={confirm} variant="danger">{deleting ? 'Deleting...' : 'Delete session'}</Button>
        </div>
      </section>
    </div>
  )
}

function StudySessionCard({ session, onEdit, onDelete }) {
  return (
    <Card className="study-session-card">
      <div className="study-session-card__main">
        <div className="study-session-card__title-row">
          <Link to={`/study-history/${session.id}`}>{session.title}</Link>
          <Badge>{activityLabel(session.activity_type)}</Badge>
        </div>
        <p className="study-session-card__metadata">
          <span>{session.subject_name}</span>
          {session.topic_name && <><span aria-hidden="true">·</span><span>{session.topic_name}</span></>}
          <span aria-hidden="true">·</span>
          <time dateTime={session.study_date}>{new Date(`${session.study_date}T12:00:00`).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })}</time>
        </p>
        {session.notes && <p className="study-session-card__notes">{session.notes}</p>}
        <div className="study-session-card__badges">
          <Badge variant="blue">{formatMinutes(session.actual_minutes)} actual</Badge>
          <Badge>{formatMinutes(session.planned_minutes)} planned</Badge>
          {session.difficulty && <Badge variant={session.difficulty === 'hard' ? 'amber' : 'neutral'}>{session.difficulty}</Badge>}
        </div>
      </div>
      <div className="learning-actions">
        <button aria-label={`Edit ${session.title}`} className="icon-button" onClick={() => onEdit(session)} type="button"><Pencil aria-hidden="true" size={16} /></button>
        <button aria-label={`Delete ${session.title}`} className="icon-button learning-actions__delete" onClick={() => onDelete(session)} type="button"><Trash2 aria-hidden="true" size={16} /></button>
      </div>
    </Card>
  )
}

function SessionList({ sessions, onEdit, onDelete, emptyTitle = 'No study sessions yet', emptyDescription = 'Record a session to start building your learning history.' }) {
  if (!sessions.length) {
    return (
      <Card className="study-empty-card">
        <EmptyState icon={BookOpen} title={emptyTitle} description={emptyDescription} />
      </Card>
    )
  }
  return (
    <div className="study-session-list">
      {sessions.map((session) => (
        <StudySessionCard key={session.id} onDelete={onDelete} onEdit={onEdit} session={session} />
      ))}
    </div>
  )
}

function StudyTimer({ subjects, topics, onSaved }) {
  const initial = (() => {
    try {
      const saved = localStorage.getItem(TIMER_STORAGE_KEY)
      const timer = saved ? JSON.parse(saved) : null
      if (timer && ['running', 'paused', 'stopped'].includes(timer.status)) {
        return { timer, error: '' }
      }
      return { timer: null, error: '' }
    } catch {
      return { timer: null, error: 'The saved timer could not be restored. You can start a new timer.' }
    }
  })()
  const [timer, setTimer] = useState(initial.timer)
  const [storageError, setStorageError] = useState(initial.error)
  const [now, setNow] = useState(0)
  const [saving, setSaving] = useState(false)
  const [saveError, setSaveError] = useState('')
  const savingRef = useRef(false)
  const elapsed = timer
    ? timer.elapsed_seconds +
      (timer.status === 'running' && now > 0
        ? Math.max(0, (now - timer.started_at) / 1000)
        : 0)
    : 0

  useEffect(() => {
    if (timer?.status === 'running') {
      const interval = window.setInterval(() => setNow(Date.now()), 1000)
      return () => window.clearInterval(interval)
    }
    return undefined
  }, [timer?.status])

  function persistTimer(value) {
    try {
      if (value) localStorage.setItem(TIMER_STORAGE_KEY, JSON.stringify(value))
      else localStorage.removeItem(TIMER_STORAGE_KEY)
      setStorageError('')
      return true
    } catch {
      setStorageError('Timer state could not be saved in this browser. Keep this page open while timing.')
      return false
    }
  }

  function startTimer(event) {
    if (!selectedSubject || !title.trim()) return
    const startedAt = Math.round(performance.timeOrigin + event.timeStamp)
    setSaveError('')
    const nextTimer = {
      status: 'running',
      started_at: startedAt,
      first_started_at: startedAt,
      elapsed_seconds: 0,
      idempotency_key: crypto.randomUUID(),
      subject_id: selectedSubject,
      topic_id: selectedTopic || null,
      title: title.trim(),
      activity_type: activityType,
      planned_minutes: Number(plannedMinutes || 0),
    }
    persistTimer(nextTimer)
    setTimer(nextTimer)
    setNow(startedAt)
  }

  const [selectedSubject, setSelectedSubject] = useState('')
  const [selectedTopic, setSelectedTopic] = useState('')
  const [title, setTitle] = useState('')
  const [activityType, setActivityType] = useState('practical_coding')
  const [plannedMinutes, setPlannedMinutes] = useState(0)

  function updateTimer(nextStatus) {
    const currentTime = Date.now()
    const elapsedSeconds =
      timer.elapsed_seconds +
      (timer.status === 'running' ? Math.max(0, (currentTime - timer.started_at) / 1000) : 0)
    const nextTimer = {
      ...timer,
      status: nextStatus,
      elapsed_seconds: elapsedSeconds,
      started_at: nextStatus === 'running' ? currentTime : null,
    }
    persistTimer(nextTimer)
    setTimer(nextTimer)
    setNow(currentTime)
  }

  async function saveTimer() {
    if (!timer || timer.status !== 'stopped' || savingRef.current) return
    if (elapsed > 86400) {
      setSaveError('A single study session cannot exceed 24 hours.')
      return
    }
    savingRef.current = true
    setSaving(true)
    setSaveError('')
    const studyDate = localDate(new Date(timer.first_started_at))
    try {
      await studySessionApi.create(
        {
          subject_id: timer.subject_id,
          topic_id: timer.topic_id,
          title: timer.title,
          activity_type: timer.activity_type,
          study_date: studyDate,
          planned_minutes: timer.planned_minutes,
          actual_minutes: Math.round(elapsed / 60),
        },
        timer.idempotency_key,
      )
      persistTimer(null)
      setTimer(null)
      onSaved()
    } catch (error) {
      setSaveError(errorMessage(error))
    } finally {
      savingRef.current = false
      setSaving(false)
    }
  }

  function discardTimer() {
    if (window.confirm('Discard this timer without saving a study session?')) {
      persistTimer(null)
      setTimer(null)
      setSaveError('')
    }
  }

  return (
    <Card className="study-timer-card">
      <div className="study-timer-card__heading">
        <span className="study-timer-card__icon"><Timer aria-hidden="true" size={19} /></span>
        <div><h2>Study timer</h2><p>Time a session or record one manually.</p></div>
      </div>
      {storageError && <p className="inline-error" role="alert">{storageError}</p>}
      {timer ? (
        <>
          <div aria-live="off" className="study-timer-display">{formatElapsed(elapsed)}</div>
          <p className="study-timer-card__context">{timer.title} · {subjects.find((subject) => subject.id === timer.subject_id)?.name}</p>
          <div className="study-timer-actions">
            {timer.status === 'running' && <Button icon={Pause} onClick={() => updateTimer('paused')} variant="secondary">Pause</Button>}
            {timer.status === 'paused' && <Button icon={Play} onClick={() => updateTimer('running')}>Resume</Button>}
            {(timer.status === 'running' || timer.status === 'paused') && <Button icon={Square} onClick={() => updateTimer('stopped')} variant="secondary">Stop</Button>}
            {timer.status === 'stopped' && <Button disabled={saving} icon={Plus} onClick={saveTimer}>{saving ? 'Saving...' : 'Save session'}</Button>}
            {timer.status === 'stopped' && <Button disabled={saving} onClick={discardTimer} variant="danger">Discard</Button>}
          </div>
        </>
      ) : (
        <>
          <div className="study-timer-settings">
            <label className="form-field">
              <span className="form-field__label">Subject</span>
              <select className="form-field__control" onChange={(event) => { setSelectedSubject(event.target.value); setSelectedTopic('') }} value={selectedSubject}>
                <option value="">Select a subject</option>
                {subjects.map((subject) => <option key={subject.id} value={subject.id}>{subject.name}</option>)}
              </select>
            </label>
            <label className="form-field">
              <span className="form-field__label">Topic (optional)</span>
              <select className="form-field__control" disabled={!selectedSubject} onChange={(event) => setSelectedTopic(event.target.value)} value={selectedTopic}>
                <option value="">No specific topic</option>
                {topics.filter((topic) => topic.subject_id === selectedSubject).map((topic) => <option key={topic.id} value={topic.id}>{topic.name}</option>)}
              </select>
            </label>
            <label className="form-field">
              <span className="form-field__label">Session title</span>
              <input className="form-field__control" maxLength={200} onChange={(event) => setTitle(event.target.value)} placeholder="What are you studying?" value={title} />
            </label>
            <label className="form-field">
              <span className="form-field__label">Activity</span>
              <select className="form-field__control" onChange={(event) => setActivityType(event.target.value)} value={activityType}>
                {activityOptions.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
              </select>
            </label>
            <label className="form-field">
              <span className="form-field__label">Planned minutes</span>
              <input className="form-field__control" max="1440" min="0" onChange={(event) => setPlannedMinutes(event.target.value)} type="number" value={plannedMinutes} />
            </label>
          </div>
          <Button disabled={!selectedSubject || !title.trim() || Number(plannedMinutes) > 1440} icon={Play} onClick={startTimer}>Start timer</Button>
        </>
      )}
      {saveError && <p className="inline-error" role="alert">{saveError}</p>}
    </Card>
  )
}

function useStudyMutations({ data, reload, navigateToHistory = false }) {
  const [dialog, setDialog] = useState(null)
  const [confirmation, setConfirmation] = useState(null)
  const navigate = useNavigate()

  async function save(payload) {
    if (dialog.record) await studySessionApi.update(dialog.record.id, payload)
    else await studySessionApi.create(payload)
    setDialog(null)
    reload()
  }

  async function remove() {
    await studySessionApi.remove(confirmation.id)
    setConfirmation(null)
    if (navigateToHistory) navigate('/study-history')
    else reload()
  }

  return {
    dialog: dialog && (
      <StudySessionDialog
        onClose={() => setDialog(null)}
        onSave={save}
        record={dialog.record}
        subjects={data?.subjects || []}
        topics={data?.topics || []}
      />
    ),
    confirmation: confirmation && (
      <DeleteSessionDialog
        onClose={() => setConfirmation(null)}
        onDelete={remove}
        session={confirmation}
      />
    ),
    openCreate: () => setDialog({ record: null }),
    openEdit: (record) => setDialog({ record }),
    openDelete: (record) => setConfirmation(record),
  }
}

export function DailyStudyPage() {
  const today = localDate()
  const load = useCallback(async (signal) => {
    const [sessions, summary, options] = await Promise.all([
      studySessionApi.today(signal),
      studySessionApi.summary(today, today, signal),
      loadOptions(signal),
    ])
    return { sessions, summary, ...options }
  }, [today])
  const { status, data, error, reload } = useLearningData(load)
  const mutations = useStudyMutations({ data, reload })
  const [timerSaved, setTimerSaved] = useState(false)
  const difference = data?.summary.difference_minutes || 0
  const differenceLabel = difference
    ? `${difference > 0 ? '+' : '-'}${formatMinutes(Math.abs(difference))}`
    : formatMinutes(0)

  return (
    <PageContainer className="learning-page study-page">
      <PageHeading title="Daily study" description="Capture what you learned and keep today's study activity on track." />
      <LoadState error={error} retry={reload} status={status}>
        {data && (
          <>
            {timerSaved && <p className="study-timer-success" role="status">Timer session saved.</p>}
            <section aria-label="Today's study summary" className="study-overview-grid">
              <Card className="study-overview-card"><span className="study-overview-card__icon"><BookOpen size={18} /></span><span>Sessions</span><strong>{data.summary.session_count}</strong><small>Recorded today</small></Card>
              <Card className="study-overview-card"><span className="study-overview-card__icon"><Clock3 size={18} /></span><span>Actual time</span><strong>{formatMinutes(data.summary.actual_minutes)}</strong><small>From saved sessions</small></Card>
              <Card className="study-overview-card"><span className="study-overview-card__icon"><CalendarDays size={18} /></span><span>Planned time</span><strong>{formatMinutes(data.summary.planned_minutes)}</strong><small>Based on session plans</small></Card>
              <Card className="study-overview-card"><span className="study-overview-card__icon"><Timer size={18} /></span><span>Difference</span><strong>{differenceLabel}</strong><small>{difference > 0 ? 'Ahead of plan' : difference < 0 ? 'Behind plan' : 'On plan'}</small></Card>
            </section>
            <div className="daily-study-grid">
              <section className="daily-study-main">
                <StudyTimer
                  onSaved={() => {
                    setTimerSaved(true)
                    reload()
                  }}
                  subjects={data.subjects}
                  topics={data.topics}
                />
                <div className="study-section-heading">
                  <div><h2>Today's sessions</h2><p>{new Date(`${today}T12:00:00`).toLocaleDateString(undefined, { weekday: 'long', month: 'long', day: 'numeric' })}</p></div>
                  <Button icon={Plus} onClick={mutations.openCreate}>Add session</Button>
                </div>
                <SessionList
                  emptyDescription="Add a session manually or start the timer when you're ready."
                  emptyTitle="No sessions recorded today"
                  onDelete={mutations.openDelete}
                  onEdit={mutations.openEdit}
                  sessions={data.sessions}
                />
              </section>
              <aside className="daily-study-aside">
                <Card className="study-breakdown-card">
                  <h2>Subjects studied</h2>
                  {data.summary.subjects_studied.length ? (
                    <ul>{data.summary.subjects_studied.map((subject) => <li key={subject.subject_id}><span>{subject.subject_name}</span><strong>{formatMinutes(subject.actual_minutes)}</strong></li>)}</ul>
                  ) : <p className="learning-muted">Subjects will appear here after you record a session.</p>}
                </Card>
                <Card className="study-breakdown-card">
                  <h2>Activity types</h2>
                  {data.summary.activity_types.length ? (
                    <ul>{data.summary.activity_types.map((activity) => <li key={activity.activity_type}><span>{activityLabel(activity.activity_type)}</span><strong>{activity.session_count}</strong></li>)}</ul>
                  ) : <p className="learning-muted">No activity recorded today.</p>}
                </Card>
                <Card className="study-history-promo">
                  <History aria-hidden="true" size={20} />
                  <h2>Review your learning history</h2>
                  <p>Search and filter all of your saved study sessions.</p>
                  <Button as={Link} to="/study-history" variant="secondary">View study history</Button>
                </Card>
              </aside>
            </div>
          </>
        )}
      </LoadState>
      {mutations.dialog}
      {mutations.confirmation}
    </PageContainer>
  )
}

const emptyFilters = {
  date_from: '',
  date_to: '',
  subject_id: '',
  topic_id: '',
  activity_type: '',
  difficulty: '',
  search: '',
  sort: 'recent',
}

export function StudyHistoryPage() {
  const [filters, setFilters] = useState(emptyFilters)
  const [page, setPage] = useState(1)
  const load = useCallback(async (signal) => {
    const params = Object.fromEntries(
      Object.entries(filters).filter(([, value]) => value !== ''),
    )
    const [sessions, options] = await Promise.all([
      studySessionApi.list({ ...params, page, page_size: 20 }, signal),
      loadOptions(signal),
    ])
    return { sessions, ...options }
  }, [filters, page])
  const { status, data, error, reload } = useLearningData(load)
  const mutations = useStudyMutations({ data, reload })
  const visibleTopics = data?.topics.filter(
    (topic) => !filters.subject_id || topic.subject_id === filters.subject_id,
  ) || []

  function changeFilter(name, value) {
    setFilters((current) => ({
      ...current,
      [name]: value,
      ...(name === 'subject_id' ? { topic_id: '' } : {}),
    }))
    setPage(1)
  }

  function clearFilters() {
    setFilters(emptyFilters)
    setPage(1)
  }

  return (
    <PageContainer className="learning-page study-page">
      <PageHeading title="Study history" description="Search, filter, and review your recorded learning sessions.">
        <Button icon={Plus} onClick={mutations.openCreate}>Add session</Button>
      </PageHeading>
      <Card className="learning-filters learning-filters--wrap study-history-filters">
        <label className="learning-search">
          <Search aria-hidden="true" size={16} />
          <input aria-label="Search session title or notes" onChange={(event) => changeFilter('search', event.target.value)} placeholder="Search title or learning notes" value={filters.search} />
        </label>
        <label className="study-filter-field"><span className="sr-only">Start date</span><input aria-label="Start date" className="learning-filter-select" onChange={(event) => changeFilter('date_from', event.target.value)} type="date" value={filters.date_from} /></label>
        <label className="study-filter-field"><span className="sr-only">End date</span><input aria-label="End date" className="learning-filter-select" onChange={(event) => changeFilter('date_to', event.target.value)} type="date" value={filters.date_to} /></label>
        <select aria-label="Filter by subject" className="learning-filter-select" onChange={(event) => changeFilter('subject_id', event.target.value)} value={filters.subject_id}>
          <option value="">All subjects</option>
          {data?.subjects.map((subject) => <option key={subject.id} value={subject.id}>{subject.name}</option>)}
        </select>
        <select aria-label="Filter by topic" className="learning-filter-select" disabled={!data} onChange={(event) => changeFilter('topic_id', event.target.value)} value={filters.topic_id}>
          <option value="">All topics</option>
          {visibleTopics.map((topic) => <option key={topic.id} value={topic.id}>{topic.name}</option>)}
        </select>
        <select aria-label="Filter by activity type" className="learning-filter-select" onChange={(event) => changeFilter('activity_type', event.target.value)} value={filters.activity_type}>
          <option value="">All activities</option>
          {activityOptions.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
        </select>
        <select aria-label="Filter by difficulty" className="learning-filter-select" onChange={(event) => changeFilter('difficulty', event.target.value)} value={filters.difficulty}>
          <option value="">All difficulties</option>
          {difficultyOptions.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
        </select>
        <select aria-label="Sort sessions" className="learning-filter-select" onChange={(event) => changeFilter('sort', event.target.value)} value={filters.sort}>
          <option value="recent">Most recent</option>
          <option value="oldest">Oldest</option>
          <option value="longest">Longest duration</option>
          <option value="shortest">Shortest duration</option>
        </select>
        <Button onClick={clearFilters} size="small" variant="secondary">Clear filters</Button>
      </Card>
      <LoadState error={error} retry={reload} status={status}>
        {data && (
          <>
            <div className="study-history-result-count">{data.sessions.total} {data.sessions.total === 1 ? 'session' : 'sessions'}</div>
            <SessionList
              emptyDescription="Try a different search or filter, or record a new session."
              emptyTitle="No matching study sessions"
              onDelete={mutations.openDelete}
              onEdit={mutations.openEdit}
              sessions={data.sessions.items}
            />
            <Pagination result={data.sessions} onPageChange={setPage} />
          </>
        )}
      </LoadState>
      {mutations.dialog}
      {mutations.confirmation}
    </PageContainer>
  )
}

export function StudySessionDetailsPage() {
  const { sessionId } = useParams()
  const navigate = useNavigate()
  const load = useCallback(async (signal) => {
    const [session, options] = await Promise.all([
      studySessionApi.get(sessionId, signal),
      loadOptions(signal),
    ])
    return { session, ...options }
  }, [sessionId])
  const { status, data, error, reload } = useLearningData(load)
  const mutations = useStudyMutations({ data, reload, navigateToHistory: true })

  return (
    <PageContainer className="learning-page study-page">
      <PageHeading title={data?.session.title || 'Study session details'} description="Review the notes and details saved for this learning session.">
        <Button as={Link} icon={ArrowLeft} to="/study-history" variant="secondary">Back to history</Button>
      </PageHeading>
      <LoadState error={error} retry={reload} status={status}>
        {data && (
          <Card className="study-session-detail">
            <div className="study-session-detail__heading">
              <div><p className="eyebrow">{activityLabel(data.session.activity_type)}</p><h2>{data.session.title}</h2></div>
              <div className="learning-actions">
                <button aria-label="Edit session" className="icon-button" onClick={() => mutations.openEdit(data.session)} type="button"><Pencil size={17} /></button>
                <button aria-label="Delete session" className="icon-button learning-actions__delete" onClick={() => mutations.openDelete(data.session)} type="button"><Trash2 size={17} /></button>
              </div>
            </div>
            <div className="study-detail-grid">
              <div><span>Subject</span><strong>{data.session.subject_name}</strong></div>
              <div><span>Topic</span><strong>{data.session.topic_name || 'No specific topic'}</strong></div>
              <div><span>Study date</span><strong>{new Date(`${data.session.study_date}T12:00:00`).toLocaleDateString()}</strong></div>
              <div><span>Actual duration</span><strong>{formatMinutes(data.session.actual_minutes)}</strong></div>
              <div><span>Planned duration</span><strong>{formatMinutes(data.session.planned_minutes)}</strong></div>
              <div><span>Time</span><strong>{data.session.start_time && data.session.end_time ? `${data.session.start_time.slice(0, 5)} – ${data.session.end_time.slice(0, 5)}` : 'Not specified'}</strong></div>
              <div><span>Difficulty</span><strong>{data.session.difficulty || 'Not specified'}</strong></div>
              <div><span>Productivity</span><strong>{data.session.productivity ? `${data.session.productivity} / 5` : 'Not rated'}</strong></div>
            </div>
            <div className="study-session-detail__notes"><h3>Learning notes</h3><p>{data.session.notes || 'No notes were added to this session.'}</p></div>
            <p className="study-session-detail__timestamps">Created {new Date(data.session.created_at).toLocaleString()} · Updated {new Date(data.session.updated_at).toLocaleString()}</p>
          </Card>
        )}
      </LoadState>
      {mutations.dialog}
      {mutations.confirmation}
      {status === 'error' && <Button onClick={() => navigate('/study-history')} variant="secondary">Return to study history</Button>}
    </PageContainer>
  )
}
