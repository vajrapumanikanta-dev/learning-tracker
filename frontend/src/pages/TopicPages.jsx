import { useCallback, useState } from 'react'
import { ArrowLeft, BookOpen, ChevronRight, FilePlus2, Plus, Search } from 'lucide-react'
import { Link, useParams } from 'react-router-dom'
import { learningApi } from '../api/roadmap.js'
import { Button, Badge, Card, EmptyState, PageContainer } from '../components/ui.jsx'
import useLearningData from '../hooks/useLearningData.js'
import {
  ActionButtons,
  DialogLayer,
  LoadState,
  PageHeading,
  Pagination,
  ResourceList,
  StatusBadge,
} from './LearningManagementShared.jsx'
import {
  difficultyOptions,
  priorityOptions,
  resourceFields,
  statusOptions,
  subtopicFields,
  titleCase,
  topicFields,
  useMutationDialog,
} from './LearningManagementUtils.js'

export function TopicsPage() {
  const [filters, setFilters] = useState({
    search: '',
    subject_id: '',
    status: '',
    difficulty: '',
    priority: '',
  })
  const [page, setPage] = useState(1)
  const load = useCallback(async (signal) => {
    const params = { page, page_size: 20 }
    for (const [key, value] of Object.entries(filters)) {
      if (value.trim()) params[key] = value.trim()
    }
    const [topics, subjects] = await Promise.all([
      learningApi.topics.list(params, signal),
      learningApi.subjects.list({ page_size: 100 }, signal),
    ])
    return { topics, subjects: subjects.items }
  }, [filters, page])
  const { status, data, error, reload } = useLearningData(load)
  const mutations = useMutationDialog(reload)

  function updateFilter(name, value) {
    setPage(1)
    setFilters((current) => ({ ...current, [name]: value }))
  }

  function openTopicDialog(record = null) {
    mutations.setDialog({
      resource: 'topics',
      label: 'topic',
      fields: topicFields(data.subjects),
      record,
    })
  }

  return (
    <PageContainer className="learning-page">
      <PageHeading
        title="Topics"
        description="Track topic status, difficulty, priority, and estimated learning time."
      >
        {data?.subjects.length > 0 && (
          <Button icon={Plus} onClick={() => openTopicDialog()}>Add topic</Button>
        )}
      </PageHeading>
      <Card className="learning-filters learning-filters--wrap">
        <label className="learning-search">
          <Search aria-hidden="true" size={17} />
          <input
            aria-label="Search topics"
            onChange={(event) => updateFilter('search', event.target.value)}
            placeholder="Search topics"
            type="search"
            value={filters.search}
          />
        </label>
        <select
          aria-label="Filter by subject"
          className="learning-filter-select"
          onChange={(event) => updateFilter('subject_id', event.target.value)}
          value={filters.subject_id}
        >
          <option value="">All subjects</option>
          {(data?.subjects || []).map((subject) => (
            <option key={subject.id} value={subject.id}>{subject.name}</option>
          ))}
        </select>
        {[
          ['status', 'All statuses', statusOptions],
          ['difficulty', 'All difficulties', difficultyOptions],
          ['priority', 'All priorities', priorityOptions],
        ].map(([name, label, options]) => (
          <select
            aria-label={`Filter by ${name}`}
            className="learning-filter-select"
            key={name}
            onChange={(event) => updateFilter(name, event.target.value)}
            value={filters[name]}
          >
            <option value="">{label}</option>
            {options.map((option) => (
              <option key={option.value} value={option.value}>{option.label}</option>
            ))}
          </select>
        ))}
      </Card>
      <LoadState error={error} retry={reload} status={status}>
        {data && (data.topics.items.length === 0 ? (
          <Card className="learning-empty-card">
            <EmptyState
              icon={BookOpen}
              title="No topics found"
              description="Add topics to a subject or change your filters."
              action={
                data.subjects.length > 0 && (
                  <Button icon={Plus} onClick={() => openTopicDialog()}>Add topic</Button>
                )
              }
            />
          </Card>
        ) : (
          <>
            <div className="topic-list">
              {data.topics.items.map((topic) => {
                const subject = data.subjects.find((item) => item.id === topic.subject_id)
                return (
                  <Card className="topic-card" key={topic.id}>
                    <div className="topic-card__main">
                      <Link className="topic-card__title" to={`/topics/${topic.id}`}>{topic.name}</Link>
                      <Link className="topic-card__subject" to={`/subjects/${topic.subject_id}`}>
                        {subject?.name || 'Subject'}
                      </Link>
                      {topic.description && <p>{topic.description}</p>}
                    </div>
                    <div className="topic-card__metadata">
                      <StatusBadge value={topic.status} />
                      {topic.difficulty && <Badge>{titleCase(topic.difficulty)}</Badge>}
                      <Badge variant={topic.priority === 'high' ? 'amber' : 'neutral'}>
                        {titleCase(topic.priority)} priority
                      </Badge>
                      {topic.estimated_minutes !== null && (
                        <span className="learning-time">{topic.estimated_minutes} min</span>
                      )}
                    </div>
                    <div className="topic-card__actions">
                      <ActionButtons
                        onEdit={() => openTopicDialog(topic)}
                        onDelete={() =>
                          mutations.setConfirmation({
                            resource: 'topics',
                            label: 'topic',
                            record: topic,
                          })
                        }
                      />
                      <Link to={`/topics/${topic.id}`}>Details <ChevronRight size={14} /></Link>
                    </div>
                  </Card>
                )
              })}
            </div>
            <Pagination result={data.topics} onPageChange={setPage} />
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

export function TopicDetailsPage() {
  const { topicId } = useParams()
  const load = useCallback(async (signal) => {
    const topic = await learningApi.topics.get(topicId, signal)
    const [subject, subtopics, resources] = await Promise.all([
      learningApi.subjects.get(topic.subject_id, signal),
      learningApi.subtopics.list({ topic_id: topicId, page_size: 100 }, signal),
      learningApi.resources.list({ topic_id: topicId, page_size: 100 }, signal),
    ])
    return {
      topic,
      subject,
      subtopics: subtopics.items,
      resources: resources.items,
    }
  }, [topicId])
  const { status, data, error, reload } = useLearningData(load)
  const mutations = useMutationDialog(reload)

  function setDelete(resource, label, record) {
    mutations.setConfirmation({ resource, label, record })
  }

  function editTopic(record = null) {
    mutations.setDialog({
      resource: 'topics',
      label: 'topic',
      fields: topicFields([], true),
      record,
      fixedPayload: { subject_id: data.subject.id },
    })
  }

  function editSubtopic(record = null) {
    mutations.setDialog({
      resource: 'subtopics',
      label: 'subtopic',
      fields: subtopicFields([], true),
      record,
      fixedPayload: { topic_id: topicId },
    })
  }

  function editResource(record = null) {
    mutations.setDialog({
      resource: 'resources',
      label: 'learning resource',
      fields: resourceFields(),
      record,
      fixedPayload: { topic_id: topicId, subject_id: null },
    })
  }

  return (
    <PageContainer className="learning-page">
      <PageHeading
        title={data?.topic.name || 'Topic details'}
        description="Manage completion, subtopics, and resources for this topic."
      >
        <Button
          as={Link}
          icon={ArrowLeft}
          to={data ? `/subjects/${data.subject.id}` : '/topics'}
          variant="secondary"
        >
          {data?.subject.name || 'Back to topics'}
        </Button>
      </PageHeading>
      <LoadState error={error} retry={reload} status={status}>
        {data && (
        <>
        <Card className="topic-detail-overview">
          <div className="topic-detail-overview__heading">
            <div>
              <Link className="topic-card__subject" to={`/subjects/${data.subject.id}`}>
                {data.subject.name}
              </Link>
              <h2>{data.topic.name}</h2>
              <p>{data.topic.description || 'No topic description added.'}</p>
            </div>
            <div className="learning-actions">
              <StatusBadge value={data.topic.status} />
              <ActionButtons
                onEdit={() => editTopic(data.topic)}
                onDelete={() => setDelete('topics', 'topic', data.topic)}
              />
            </div>
          </div>
          <div className="topic-card__metadata">
            {data.topic.difficulty && <Badge>{titleCase(data.topic.difficulty)}</Badge>}
            <Badge variant={data.topic.priority === 'high' ? 'amber' : 'neutral'}>
              {titleCase(data.topic.priority)} priority
            </Badge>
            {data.topic.estimated_minutes !== null && (
              <span className="learning-time">Estimated {data.topic.estimated_minutes} min</span>
            )}
          </div>
          {data.topic.notes && <p className="learning-description">{data.topic.notes}</p>}
        </Card>

        <section className="learning-content-section">
          <div className="learning-section-heading">
            <div>
              <h2>Subtopics</h2>
              <p>Break this topic into smaller, trackable steps.</p>
            </div>
            <Button icon={Plus} onClick={() => editSubtopic()}>Add subtopic</Button>
          </div>
          {data.subtopics.length ? (
            <div className="subtopic-list">
              {data.subtopics.map((subtopic) => (
                <Card className="subtopic-card" key={subtopic.id}>
                  <div>
                    <h3>{subtopic.name}</h3>
                    {subtopic.description && <p>{subtopic.description}</p>}
                  </div>
                  <StatusBadge value={subtopic.status} />
                  <ActionButtons
                    onEdit={() => editSubtopic(subtopic)}
                    onDelete={() => setDelete('subtopics', 'subtopic', subtopic)}
                  />
                </Card>
              ))}
            </div>
          ) : (
            <p className="learning-muted">No subtopics added yet.</p>
          )}
        </section>

        <section className="learning-content-section">
          <div className="learning-section-heading">
            <div>
              <h2>Learning resources</h2>
              <p>Attach references that help with this topic.</p>
            </div>
            <Button icon={FilePlus2} onClick={() => editResource()}>Add resource</Button>
          </div>
          <ResourceList
            onDelete={(resource) => setDelete('resources', 'learning resource', resource)}
            onEdit={editResource}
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
