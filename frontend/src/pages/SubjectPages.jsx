import { useCallback, useState } from 'react'
import { ArrowLeft, BookOpen, ChevronRight, FilePlus2, Plus, Search } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { fetchDashboardSummary } from '../api/dashboard.js'
import { learningApi } from '../api/roadmap.js'
import { Badge, Button, Card, EmptyState, PageContainer } from '../components/ui.jsx'
import useLearningData from '../hooks/useLearningData.js'
import {
  ActionButtons,
  DialogLayer,
  LoadState,
  PageHeading,
  Pagination,
  ProgressBar,
  ResourceList,
  StatusBadge,
} from './LearningManagementShared.jsx'
import {
  getProgressMap,
  resourceFields,
  statusOptions,
  subjectFields,
  titleCase,
  topicFields,
  useMutationDialog,
} from './LearningManagementUtils.js'

export function SubjectsPage() {
  const [filters, setFilters] = useState({ search: '', phase_id: '', status: '' })
  const [page, setPage] = useState(1)
  const load = useCallback(async (signal) => {
    const params = { page, page_size: 20 }
    if (filters.search.trim()) params.search = filters.search.trim()
    if (filters.phase_id) params.phase_id = filters.phase_id
    if (filters.status) params.status = filters.status
    const [subjects, phases, summary] = await Promise.all([
      learningApi.subjects.list(params, signal),
      learningApi.phases.list({ page_size: 100 }, signal),
      fetchDashboardSummary(signal),
    ])
    return { subjects, phases: phases.items, summary }
  }, [filters, page])
  const { status, data, error, reload } = useLearningData(load)
  const mutations = useMutationDialog(reload)
  const progress = getProgressMap(data?.summary, 'subjects')

  function updateFilter(name, value) {
    setPage(1)
    setFilters((current) => ({ ...current, [name]: value }))
  }

  function openSubjectDialog(record = null) {
    mutations.setDialog({
      resource: 'subjects',
      label: 'subject',
      fields: subjectFields(data.phases),
      record,
    })
  }

  return (
    <PageContainer className="learning-page">
      <PageHeading
        title="Subjects"
        description="Browse and manage the subjects in your roadmap."
      >
        {data?.phases.length > 0 && (
          <Button icon={Plus} onClick={() => openSubjectDialog()}>
            Add subject
          </Button>
        )}
      </PageHeading>
      <Card className="learning-filters">
        <label className="learning-search">
          <Search aria-hidden="true" size={17} />
          <input
            aria-label="Search subjects"
            onChange={(event) => updateFilter('search', event.target.value)}
            placeholder="Search subjects"
            type="search"
            value={filters.search}
          />
        </label>
        <select
          aria-label="Filter by phase"
          className="learning-filter-select"
          onChange={(event) => updateFilter('phase_id', event.target.value)}
          value={filters.phase_id}
        >
          <option value="">All phases</option>
          {(data?.phases || []).map((phase) => (
            <option key={phase.id} value={phase.id}>{phase.name}</option>
          ))}
        </select>
        <select
          aria-label="Filter by status"
          className="learning-filter-select"
          onChange={(event) => updateFilter('status', event.target.value)}
          value={filters.status}
        >
          <option value="">All statuses</option>
          {statusOptions.map((option) => (
            <option key={option.value} value={option.value}>{option.label}</option>
          ))}
        </select>
      </Card>
      <LoadState error={error} retry={reload} status={status}>
        {data && (data.subjects.items.length === 0 ? (
          <Card className="learning-empty-card">
            <EmptyState
              icon={BookOpen}
              title="No subjects found"
              description="Add a subject to a phase or adjust your filters."
              action={
                data.phases.length > 0 && (
                  <Button icon={Plus} onClick={() => openSubjectDialog()}>
                    Add subject
                  </Button>
                )
              }
            />
          </Card>
        ) : (
          <>
            <div className="subject-grid">
              {data.subjects.items.map((subject) => {
                const stats = progress.get(subject.id)
                return (
                  <Card className="subject-card" key={subject.id}>
                    <div className="learning-row-heading">
                      <Link className="subject-card__title" to={`/subjects/${subject.id}`}>
                        {subject.name}
                      </Link>
                      <ActionButtons
                        onEdit={() => openSubjectDialog(subject)}
                        onDelete={() =>
                          mutations.setConfirmation({
                            resource: 'subjects',
                            label: 'subject',
                            record: subject,
                          })
                        }
                      />
                    </div>
                    <p className="subject-card__phase">
                      {data.phases.find((phase) => phase.id === subject.phase_id)?.name || 'Phase'}
                    </p>
                    {subject.description && <p className="learning-description">{subject.description}</p>}
                    <div className="subject-card__meta">
                      <StatusBadge value={subject.status} />
                      <span>{stats?.completed_topics ?? 0} / {stats?.total_topics ?? 0} topics</span>
                      <strong>{stats?.progress_percent ?? 0}%</strong>
                    </div>
                    <ProgressBar label={`${subject.name} progress`} value={stats?.progress_percent} />
                    <div className="subject-card__footer">
                      <span>{subject.week_ids.length ? `${subject.week_ids.length} linked weeks` : 'No weeks linked'}</span>
                      <Link to={`/subjects/${subject.id}`}>Open details <ChevronRight size={14} /></Link>
                    </div>
                  </Card>
                )
              })}
            </div>
            <Pagination result={data.subjects} onPageChange={setPage} />
          </>
        ))}
      </LoadState>
      <DialogLayer
        confirmation={
          mutations.confirmation && {
            ...mutations.confirmation,
            name: mutations.confirmation.record.name,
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

export function SubjectDetailsPage() {
  const { subjectId } = useParams()
  const load = useCallback(async (signal) => {
    const [subject, topics, resources, summary] = await Promise.all([
      learningApi.subjects.get(subjectId, signal),
      learningApi.topics.list({ subject_id: subjectId, page_size: 100 }, signal),
      learningApi.resources.list({ subject_id: subjectId, page_size: 100 }, signal),
      fetchDashboardSummary(signal),
    ])
    return { subject, topics: topics.items, resources: resources.items, summary }
  }, [subjectId])
  const { status, data, error, reload } = useLearningData(load)
  const mutations = useMutationDialog(reload)
  const stats = data && getProgressMap(data.summary, 'subjects').get(subjectId)

  function setDelete(resource, label, record) {
    mutations.setConfirmation({ resource, label, record })
  }

  function topicDialog(record = null) {
    mutations.setDialog({
      resource: 'topics',
      label: 'topic',
      fields: topicFields([], true),
      record,
      fixedPayload: { subject_id: subjectId },
    })
  }

  function resourceDialog(record = null) {
    mutations.setDialog({
      resource: 'resources',
      label: 'learning resource',
      fields: resourceFields(),
      record,
      fixedPayload: { subject_id: subjectId, topic_id: null },
    })
  }

  return (
    <PageContainer className="learning-page">
      <PageHeading
        title={data?.subject.name || 'Subject details'}
        description="Manage topics and learning resources for this subject."
      >
        <Button as={Link} icon={ArrowLeft} to="/subjects" variant="secondary">
          All subjects
        </Button>
      </PageHeading>
      <LoadState error={error} retry={reload} status={status}>
        {data && (
        <>
        <Card className="subject-detail-overview">
          <div className="subject-detail-overview__heading">
            <div>
              <p className="eyebrow">
                {data.summary.subjects.find((item) => item.subject_id === subjectId)?.phase_name || 'Learning phase'}
              </p>
              <h2>{data.subject.name}</h2>
              <p>{data.subject.description || 'Add a description from the subject list.'}</p>
            </div>
            <StatusBadge value={data.subject.status} />
          </div>
          <div className="subject-detail-overview__stats">
            <div><strong>{stats?.progress_percent ?? 0}%</strong><span>Topic completion</span></div>
            <div><strong>{stats?.completed_topics ?? 0} / {stats?.total_topics ?? 0}</strong><span>Topics completed</span></div>
            <div><strong>{data.subject.week_ids.length}</strong><span>Linked weeks</span></div>
          </div>
          <ProgressBar label={`${data.subject.name} progress`} value={stats?.progress_percent} />
        </Card>

        <section className="learning-content-section">
          <div className="learning-section-heading">
            <div>
              <h2>Topics</h2>
              <p>Topic completion contributes to subject and roadmap progress.</p>
            </div>
            <Button icon={Plus} onClick={() => topicDialog()}>Add topic</Button>
          </div>
          {data.topics.length ? (
            <div className="topic-list">
              {data.topics.map((topic) => (
                <Card className="topic-card" key={topic.id}>
                  <div className="topic-card__main">
                    <Link className="topic-card__title" to={`/topics/${topic.id}`}>{topic.name}</Link>
                    {topic.description && <p>{topic.description}</p>}
                    <div className="topic-card__metadata">
                      <StatusBadge value={topic.status} />
                      {topic.difficulty && <Badge>{titleCase(topic.difficulty)}</Badge>}
                      <Badge variant={topic.priority === 'high' ? 'amber' : 'neutral'}>
                        {titleCase(topic.priority)} priority
                      </Badge>
                      {topic.estimated_minutes !== null && <span className="learning-time">{topic.estimated_minutes} min</span>}
                    </div>
                  </div>
                  <div className="topic-card__actions">
                    <ActionButtons
                      onEdit={() => topicDialog(topic)}
                      onDelete={() => setDelete('topics', 'topic', topic)}
                    />
                    <Link to={`/topics/${topic.id}`}>Details <ChevronRight size={14} /></Link>
                  </div>
                </Card>
              ))}
            </div>
          ) : (
            <Card className="learning-empty-card">
              <EmptyState
                icon={BookOpen}
                title="No topics yet"
                description="Add the actual topics from your roadmap when you are ready."
                action={<Button icon={Plus} onClick={() => topicDialog()}>Add topic</Button>}
              />
            </Card>
          )}
        </section>

        <section className="learning-content-section">
          <div className="learning-section-heading">
            <div>
              <h2>Learning resources</h2>
              <p>Keep useful links attached to this subject.</p>
            </div>
            <Button icon={FilePlus2} onClick={() => resourceDialog()}>Add resource</Button>
          </div>
          <ResourceList
            onDelete={(resource) => setDelete('resources', 'learning resource', resource)}
            onEdit={resourceDialog}
            resources={data.resources}
          />
        </section>
        </>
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
    </PageContainer>
  )
}
