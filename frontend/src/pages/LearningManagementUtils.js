import { useCallback, useState } from 'react'
import { learningApi } from '../api/roadmap.js'

export const pageSize = 100
export const statusOptions = [
  { value: 'not_started', label: 'Not started' },
  { value: 'in_progress', label: 'In progress' },
  { value: 'completed', label: 'Completed' },
]
export const difficultyOptions = [
  { value: 'beginner', label: 'Beginner' },
  { value: 'intermediate', label: 'Intermediate' },
  { value: 'advanced', label: 'Advanced' },
]
export const priorityOptions = [
  { value: 'low', label: 'Low' },
  { value: 'medium', label: 'Medium' },
  { value: 'high', label: 'High' },
]
export const resourceTypeOptions = [
  { value: 'article', label: 'Article' },
  { value: 'video', label: 'Video' },
  { value: 'course', label: 'Course' },
  { value: 'documentation', label: 'Documentation' },
  { value: 'book', label: 'Book' },
  { value: 'repository', label: 'Repository' },
  { value: 'other', label: 'Other' },
]

export function phaseFields() {
  return [
    { name: 'name', label: 'Phase name', required: true },
    { name: 'description', label: 'Description', type: 'textarea', nullable: true },
    { name: 'display_order', label: 'Display order', type: 'number', required: true, defaultValue: 1 },
    { name: 'duration_weeks', label: 'Duration in weeks', type: 'number', required: true, defaultValue: 1 },
    { name: 'start_date', label: 'Start date', type: 'date', nullable: true },
    { name: 'target_end_date', label: 'Target end date', type: 'date', nullable: true },
    { name: 'status', label: 'Status', type: 'select', required: true, options: statusOptions, defaultValue: 'not_started' },
  ]
}

export function weekFields(phases, fixedPhase = false) {
  const fields = [
    {
      name: 'phase_id',
      label: 'Phase',
      type: 'select',
      required: true,
      options: phases.map((phase) => ({ value: phase.id, label: phase.name })),
    },
    { name: 'week_number', label: 'Week number (1-36)', type: 'number', required: true },
    { name: 'title', label: 'Week title', required: true },
    { name: 'goal', label: 'Goal', type: 'textarea', nullable: true },
  ]
  return fixedPhase ? fields.filter((field) => field.name !== 'phase_id') : fields
}

export function subjectFields(phases, weeks = null, fixedPhase = false) {
  const fields = [
    {
      name: 'phase_id',
      label: 'Phase',
      type: 'select',
      required: true,
      options: phases.map((phase) => ({ value: phase.id, label: phase.name })),
    },
    { name: 'name', label: 'Subject name', required: true },
    { name: 'description', label: 'Description', type: 'textarea', nullable: true },
    { name: 'display_order', label: 'Display order', type: 'number', defaultValue: 0 },
    { name: 'start_date', label: 'Start date', type: 'date', nullable: true },
    { name: 'target_end_date', label: 'Target end date', type: 'date', nullable: true },
    { name: 'status', label: 'Status', type: 'select', required: true, options: statusOptions, defaultValue: 'not_started' },
  ]
  if (weeks) {
    fields.push({
      name: 'week_ids',
      label: 'Weeks',
      type: 'multiselect',
      options: weeks.map((week) => ({
        value: week.id,
        label: `Week ${week.week_number}: ${week.title}`,
      })),
      help: 'Use Ctrl or Command to select multiple weeks.',
    })
  }
  return fixedPhase ? fields.filter((field) => field.name !== 'phase_id') : fields
}

export function topicFields(subjects, fixedSubject = false) {
  const fields = [
    {
      name: 'subject_id',
      label: 'Subject',
      type: 'select',
      required: true,
      options: subjects.map((subject) => ({ value: subject.id, label: subject.name })),
    },
    { name: 'name', label: 'Topic name', required: true },
    { name: 'description', label: 'Description', type: 'textarea', nullable: true },
    { name: 'difficulty', label: 'Difficulty', type: 'select', nullable: true, options: difficultyOptions },
    { name: 'priority', label: 'Priority', type: 'select', required: true, options: priorityOptions, defaultValue: 'medium' },
    { name: 'estimated_minutes', label: 'Estimated minutes', type: 'number', nullable: true },
    { name: 'status', label: 'Status', type: 'select', required: true, options: statusOptions, defaultValue: 'not_started' },
    { name: 'started_at', label: 'Start date', type: 'date', nullable: true },
    { name: 'completed_at', label: 'Completion date', type: 'date', nullable: true },
    { name: 'notes', label: 'Notes', type: 'textarea', nullable: true },
    { name: 'display_order', label: 'Display order', type: 'number', defaultValue: 0 },
  ]
  return fixedSubject ? fields.filter((field) => field.name !== 'subject_id') : fields
}

export function subtopicFields(topics, fixedTopic = false) {
  const fields = [
    {
      name: 'topic_id',
      label: 'Topic',
      type: 'select',
      required: true,
      options: topics.map((topic) => ({ value: topic.id, label: topic.name })),
    },
    { name: 'name', label: 'Subtopic name', required: true },
    { name: 'description', label: 'Description', type: 'textarea', nullable: true },
    { name: 'status', label: 'Status', type: 'select', required: true, options: statusOptions, defaultValue: 'not_started' },
    { name: 'display_order', label: 'Display order', type: 'number', defaultValue: 0 },
  ]
  return fixedTopic ? fields.filter((field) => field.name !== 'topic_id') : fields
}

export function resourceFields() {
  return [
    { name: 'title', label: 'Resource title', required: true },
    { name: 'url', label: 'URL', type: 'url', required: true },
    { name: 'resource_type', label: 'Type', type: 'select', required: true, options: resourceTypeOptions },
    { name: 'description', label: 'Description', type: 'textarea', nullable: true },
  ]
}

export function titleCase(value = '') {
  return value.replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase())
}

export function getProgressMap(summary, key) {
  return new Map(
    (summary?.[key] || []).map((item) => [
      item[key === 'phases' ? 'phase_id' : 'subject_id'],
      item,
    ]),
  )
}

export function useMutationDialog(reload) {
  const [dialog, setDialog] = useState(null)
  const [confirmation, setConfirmation] = useState(null)

  const save = useCallback(async (payload) => {
    const client = learningApi[dialog.resource]
    if (dialog.record) await client.update(dialog.record.id, payload)
    else await client.create(payload)
    setDialog(null)
    reload()
  }, [dialog, reload])

  const remove = useCallback(async () => {
    await learningApi[confirmation.resource].remove(confirmation.record.id)
    setConfirmation(null)
    reload()
  }, [confirmation, reload])

  return { dialog, setDialog, confirmation, setConfirmation, save, remove }
}
