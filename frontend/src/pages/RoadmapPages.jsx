import { useCallback, useState } from 'react'
import { ArrowLeft, BookOpen, ChevronDown, ChevronRight, Plus } from 'lucide-react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { fetchDashboardSummary } from '../api/dashboard.js'
import { learningApi } from '../api/roadmap.js'
import { Button, Card, EmptyState, PageContainer } from '../components/ui.jsx'
import useLearningData from '../hooks/useLearningData.js'
import {
  ActionButtons,
  DialogLayer,
  LoadState,
  PageHeading,
  ProgressBar,
  StatusBadge,
} from './LearningManagementShared.jsx'
import {
  getProgressMap,
  phaseFields,
  subjectFields,
  useMutationDialog,
  weekFields,
} from './LearningManagementUtils.js'

function loadRoadmap(signal) {
  return Promise.all([
    learningApi.phases.list({ page_size: 100 }, signal),
    learningApi.weeks.list({ page_size: 100 }, signal),
    learningApi.subjects.list({ page_size: 100 }, signal),
    fetchDashboardSummary(signal),
  ]).then(([phases, weeks, subjects, summary]) => ({
    phases: phases.items,
    weeks: weeks.items,
    subjects: subjects.items,
    summary,
  }))
}

function deletePrompt(resource, label, record) {
  return { resource, label, record }
}

export function RoadmapPage() {
  const { status, data, error, reload } = useLearningData(loadRoadmap)
  const [expanded, setExpanded] = useState({})
  const mutations = useMutationDialog(reload)
  const phaseProgress = getProgressMap(data?.summary, 'phases')
  const subjectProgress = getProgressMap(data?.summary, 'subjects')

  function openDialog(resource, label, fields, record, fixedPayload = {}) {
    mutations.setDialog({ resource, label, fields, record, fixedPayload })
  }

  function askDelete(resource, label, record) {
    mutations.setConfirmation(deletePrompt(resource, label, record))
  }

  return (
    <PageContainer className="learning-page">
      <PageHeading
        title="Learning roadmap"
        description="Organize phases, weeks, subjects, and learning goals."
      >
        <Button
          icon={Plus}
          onClick={() => openDialog('phases', 'phase', phaseFields())}
        >
          Add phase
        </Button>
      </PageHeading>
      <LoadState error={error} retry={reload} status={status}>
        {data && (data.phases.length === 0 ? (
          <Card className="learning-empty-card">
            <EmptyState
              icon={BookOpen}
              title="Your roadmap is ready"
              description="Add your first phase when you are ready. No sample learning records have been added."
              action={
                <Button
                  icon={Plus}
                  onClick={() => openDialog('phases', 'phase', phaseFields())}
                >
                  Add phase
                </Button>
              }
            />
          </Card>
        ) : (
          <div className="phase-list">
            {data.phases.map((phase) => {
              const isOpen = expanded[phase.id] ?? true
              const weeks = data.weeks.filter((week) => week.phase_id === phase.id)
              const subjects = data.subjects.filter((subject) => subject.phase_id === phase.id)
              const progress = phaseProgress.get(phase.id)
              return (
                <Card className="phase-card" key={phase.id}>
                  <div className="phase-card__heading">
                    <button
                      aria-expanded={isOpen}
                      className="phase-card__toggle"
                      onClick={() =>
                        setExpanded((current) => ({ ...current, [phase.id]: !isOpen }))
                      }
                      type="button"
                    >
                      {isOpen ? <ChevronDown size={19} /> : <ChevronRight size={19} />}
                      <span>
                        <strong>{phase.name}</strong>
                        <small>Phase {phase.display_order} - {phase.duration_weeks} weeks</small>
                      </span>
                    </button>
                    <div className="phase-card__meta">
                      <StatusBadge value={phase.status} />
                      <span>{progress?.progress_percent ?? 0}%</span>
                      <Link className="phase-detail-link" to={`/phases/${phase.id}`}>
                        Details
                      </Link>
                      <ActionButtons
                        onEdit={() => openDialog('phases', 'phase', phaseFields(), phase)}
                        onDelete={() => askDelete('phases', 'phase', phase)}
                      />
                    </div>
                  </div>
                  <ProgressBar label={`${phase.name} progress`} value={progress?.progress_percent} />
                  {isOpen && (
                    <div className="phase-card__content">
                      {phase.description && <p className="learning-description">{phase.description}</p>}
                      <div className="learning-section-heading">
                        <h3>Weeks</h3>
                        <Button
                          icon={Plus}
                          onClick={() =>
                            openDialog(
                              'weeks',
                              'week',
                              weekFields([phase], true),
                              null,
                              { phase_id: phase.id },
                            )
                          }
                          size="small"
                          variant="secondary"
                        >
                          Add week
                        </Button>
                      </div>
                      {weeks.length ? (
                        <div className="week-grid">
                          {weeks.map((week) => (
                            <div className="week-card" key={week.id}>
                              <div className="learning-row-heading">
                                <div>
                                  <span className="week-number">Week {week.week_number}</span>
                                  <h4>{week.title}</h4>
                                </div>
                                <ActionButtons
                                  onEdit={() =>
                                    openDialog(
                                      'weeks',
                                      'week',
                                      weekFields([phase], true),
                                      week,
                                      { phase_id: phase.id },
                                    )
                                  }
                                  onDelete={() => askDelete('weeks', 'week', week)}
                                />
                              </div>
                              {week.goal && <p>{week.goal}</p>}
                              <div className="week-card__subjects">
                                {subjects
                                  .filter((subject) => subject.week_ids.includes(week.id))
                                  .map((subject) => (
                                    <Link key={subject.id} to={`/subjects/${subject.id}`}>
                                      {subject.name}
                                    </Link>
                                  ))}
                              </div>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="learning-muted">No weeks added to this phase yet.</p>
                      )}
                      <div className="learning-section-heading">
                        <h3>Subjects</h3>
                        <Button
                          icon={Plus}
                          onClick={() =>
                            openDialog(
                              'subjects',
                              'subject',
                              subjectFields([phase], weeks, true),
                              null,
                              { phase_id: phase.id },
                            )
                          }
                          size="small"
                          variant="secondary"
                        >
                          Add subject
                        </Button>
                      </div>
                      {subjects.length ? (
                        <div className="subject-grid">
                          {subjects.map((subject) => {
                            const stats = subjectProgress.get(subject.id)
                            return (
                              <Card className="subject-card" key={subject.id}>
                                <div className="learning-row-heading">
                                  <Link className="subject-card__title" to={`/subjects/${subject.id}`}>
                                    {subject.name}
                                  </Link>
                                  <ActionButtons
                                    onEdit={() =>
                                      openDialog(
                                        'subjects',
                                        'subject',
                                        subjectFields([phase], weeks, true),
                                        subject,
                                        { phase_id: phase.id },
                                      )
                                    }
                                    onDelete={() => askDelete('subjects', 'subject', subject)}
                                  />
                                </div>
                                <div className="subject-card__meta">
                                  <StatusBadge value={subject.status} />
                                  <span>{stats?.completed_topics ?? 0} / {stats?.total_topics ?? 0} topics</span>
                                  <strong>{stats?.progress_percent ?? 0}%</strong>
                                </div>
                                <ProgressBar
                                  label={`${subject.name} progress`}
                                  value={stats?.progress_percent}
                                />
                              </Card>
                            )
                          })}
                        </div>
                      ) : (
                        <p className="learning-muted">No subjects added to this phase yet.</p>
                      )}
                    </div>
                  )}
                </Card>
              )
            })}
          </div>
        ))}
      </LoadState>
      <DialogLayer
        confirmation={
          mutations.confirmation && {
            ...mutations.confirmation,
            name: mutations.confirmation.record.name || mutations.confirmation.record.title,
          }
        }
        dialog={mutations.dialog}
        onClose={() => {
          mutations.setDialog(null)
          mutations.setConfirmation(null)
        }}
        onDelete={mutations.remove}
        onSave={mutations.save}
      />
    </PageContainer>
  )
}

export function PhaseDetailsPage() {
  const { phaseId } = useParams()
  const navigate = useNavigate()
  const load = useCallback(async (signal) => {
    const [phase, weeks, subjects, summary] = await Promise.all([
      learningApi.phases.get(phaseId, signal),
      learningApi.weeks.list({ phase_id: phaseId, page_size: 100 }, signal),
      learningApi.subjects.list({ phase_id: phaseId, page_size: 100 }, signal),
      fetchDashboardSummary(signal),
    ])
    return { phase, weeks: weeks.items, subjects: subjects.items, summary }
  }, [phaseId])
  const { status, data, error, reload } = useLearningData(load)
  const mutations = useMutationDialog(reload)
  const phaseStats = data && getProgressMap(data.summary, 'phases').get(phaseId)
  const subjectStats = getProgressMap(data?.summary, 'subjects')

  function askDelete(resource, label, record) {
    mutations.setConfirmation({ resource, label, record })
  }

  return (
    <PageContainer className="learning-page">
      <PageHeading
        title={data?.phase.name || 'Phase details'}
        description="Manage the weeks and subjects in this learning phase."
      >
        <Button as={Link} icon={ArrowLeft} to="/roadmap" variant="secondary">
          Back to roadmap
        </Button>
      </PageHeading>
      <LoadState error={error} retry={reload} status={status}>
        {data && (
        <Card className="phase-detail-card">
          <div className="phase-detail-card__overview">
            <div>
              <p className="eyebrow">Phase {data.phase.display_order}</p>
              <h2>{data.phase.name}</h2>
              <p>{data.phase.description || 'Add a description to outline this phase.'}</p>
            </div>
            <div className="phase-detail-card__actions">
              <StatusBadge value={data.phase.status} />
              <ActionButtons
                onEdit={() =>
                  mutations.setDialog({
                    resource: 'phases',
                    label: 'phase',
                    fields: phaseFields(),
                    record: data.phase,
                  })
                }
                onDelete={() => askDelete('phases', 'phase', data.phase)}
              />
            </div>
          </div>
          <ProgressBar label={`${data.phase.name} progress`} value={phaseStats?.progress_percent} />
          <div className="learning-section-heading">
            <h3>Weeks</h3>
            <Button
              icon={Plus}
              onClick={() =>
                mutations.setDialog({
                  resource: 'weeks',
                  label: 'week',
                  fields: weekFields([data.phase], true),
                  fixedPayload: { phase_id: data.phase.id },
                })
              }
              size="small"
              variant="secondary"
            >
              Add week
            </Button>
          </div>
          {data.weeks.length ? (
            <div className="week-grid">
              {data.weeks.map((week) => (
                <div className="week-card" key={week.id}>
                  <div className="learning-row-heading">
                    <div>
                      <span className="week-number">Week {week.week_number}</span>
                      <h4>{week.title}</h4>
                    </div>
                    <ActionButtons
                      onEdit={() =>
                        mutations.setDialog({
                          resource: 'weeks',
                          label: 'week',
                          fields: weekFields([data.phase], true),
                          record: week,
                          fixedPayload: { phase_id: data.phase.id },
                        })
                      }
                      onDelete={() => askDelete('weeks', 'week', week)}
                    />
                  </div>
                  {week.goal && <p>{week.goal}</p>}
                  <div className="week-card__subjects">
                    {data.subjects
                      .filter((subject) => subject.week_ids.includes(week.id))
                      .map((subject) => (
                        <Link key={subject.id} to={`/subjects/${subject.id}`}>{subject.name}</Link>
                      ))}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="learning-muted">No weeks added to this phase yet.</p>
          )}
          <div className="learning-section-heading">
            <h3>Subjects</h3>
            <Button
              icon={Plus}
              onClick={() =>
                mutations.setDialog({
                  resource: 'subjects',
                  label: 'subject',
                  fields: subjectFields([data.phase], data.weeks, true),
                  fixedPayload: { phase_id: data.phase.id },
                })
              }
              size="small"
              variant="secondary"
            >
              Add subject
            </Button>
          </div>
          {data.subjects.length ? (
            <div className="subject-grid">
              {data.subjects.map((subject) => {
                const stats = subjectStats.get(subject.id)
                return (
                  <Card className="subject-card" key={subject.id}>
                    <div className="learning-row-heading">
                      <Link className="subject-card__title" to={`/subjects/${subject.id}`}>
                        {subject.name}
                      </Link>
                      <ActionButtons
                        onEdit={() =>
                          mutations.setDialog({
                            resource: 'subjects',
                            label: 'subject',
                            fields: subjectFields([data.phase], data.weeks, true),
                            record: subject,
                            fixedPayload: { phase_id: data.phase.id },
                          })
                        }
                        onDelete={() => askDelete('subjects', 'subject', subject)}
                      />
                    </div>
                    <div className="subject-card__meta">
                      <StatusBadge value={subject.status} />
                      <span>{stats?.completed_topics ?? 0} / {stats?.total_topics ?? 0} topics</span>
                      <strong>{stats?.progress_percent ?? 0}%</strong>
                    </div>
                    <ProgressBar label={`${subject.name} progress`} value={stats?.progress_percent} />
                  </Card>
                )
              })}
            </div>
          ) : (
            <p className="learning-muted">No subjects added to this phase yet.</p>
          )}
        </Card>
        )}
      </LoadState>
      <DialogLayer
        confirmation={
          mutations.confirmation && {
            ...mutations.confirmation,
            name: mutations.confirmation.record.name || mutations.confirmation.record.title,
          }
        }
        dialog={mutations.dialog}
        onClose={() => {
          mutations.setDialog(null)
          mutations.setConfirmation(null)
        }}
        onDelete={mutations.remove}
        onSave={mutations.save}
      />
      {status === 'error' && (
        <Button onClick={() => navigate('/roadmap')} variant="secondary">
          Return to roadmap
        </Button>
      )}
    </PageContainer>
  )
}
