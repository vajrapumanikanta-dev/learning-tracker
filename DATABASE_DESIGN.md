# Database Design

The application uses PostgreSQL with SQLAlchemy 2.0 typed mappings and Alembic
migrations. Primary keys are application-generated UUIDs. Mutable records have
timezone-aware creation and update timestamps.

## Tables and relationships

```text
phases 1 ── * weeks
phases 1 ── * subjects
subjects * ── * weeks (subject_weeks; phase-consistent composite FKs)
subjects 1 ── * topics 1 ── * subtopics
topics * ── * topics (topic_prerequisites)
subjects 1 ── * study_sessions; topics 0..1 ── * study_sessions
subjects 1 ── * assignments; topics 0..1 ── * assignments
projects 1 ── * project_stages 1 ── * project_tasks
projects 1 ── * project_tasks
projects 1 ── * project_technologies
subjects 1 ── * revisions; topics 0..1 ── * revisions
assignment/revision records 1 ── 0..1 in-app due notification (polymorphic source)
subjects 0..1 ── * interview_questions
subjects or topics 1 ── * learning_resources (exactly one parent)
activity_logs reference an entity by type and UUID
```

`subject_weeks` is an association object with composite foreign keys to both
the subject and week phase. This allows subjects to span multiple weeks while
preventing cross-phase links. `topic_prerequisites` stores prerequisite links
without duplicating topic data; cycle detection belongs in the service layer.

Study sessions, assignments, and revisions have composite topic/subject
foreign keys, so an optional topic must belong to the selected subject.
Project task stage/project
consistency is enforced similarly. Learning resources must reference exactly
one subject or topic. Activity log entity references are polymorphic and
application-managed so historical events can remain after an entity is
removed.

Study sessions store a title, activity type, study date, optional start/end
times, planned and actual minutes, notes, optional difficulty/productivity
ratings, and the shared creation/update timestamps. A nullable unique
idempotency key prevents timer retries from creating duplicate sessions.
Activity values include theory, practical coding, exercises, project
development, revision, interview preparation, research, and other.

## Integrity and indexes

Database check constraints validate statuses, difficulty, priority, date
ordering, nonnegative planned/actual session minutes, valid session time order,
session productivity, and 1–5 understanding/confidence scores. Unique
constraints prevent duplicate phase names/orders, subject/topic names within
their parent, week numbers, project stage names/orders, and project technology
names.

Foreign-key columns and common date/status filters are indexed. Destructive
deletes are restricted for learning records with history; project-owned
stages/tasks/technologies and pure join rows use cascades where appropriate.
Study time is recorded independently from topic completion. Migration
`8e6e1d7f0a31` adds the Stage 8 session fields and indexes while backfilling
existing rows; downgrade preserves safety by refusing to drop `research` or
`other` activity values.

## Stage 9

Migration `4d7b0a9c2e61` adds assigned dates and nonnegative estimated/actual
minutes to assignments, adds the `on_hold` assignment state, and extends
revisions with a required subject, optional topic, title, time, priority, and
pending/completed/skipped status. Existing revisions are backfilled with their
topic's subject, a generic title, medium priority, and status inferred from
`completed_at`. Study and assignment history is retained; their topic/subject
foreign keys remain restrictive.

The `notifications` table stores in-app due reminders with a unique
source-type/source-ID/category key, so synchronizing reminders does not create
duplicates. Notifications intentionally use a polymorphic source rather than
foreign keys to both assignment and revision tables. The API reconciles
eligible reminders on reads and dismisses notifications whose source no longer
needs a reminder. There is no separate calendar-event table; calendar queries
aggregate study sessions, revisions, and assignment due dates.
