import { lazy, Suspense } from 'react'
import {
  AlertCircle,
  BookOpen,
  CalendarDays,
  CheckCircle2,
  Clock3,
  FolderKanban,
  RotateCcw,
  Target,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { Badge, Button, Card, EmptyState, LoadingIndicator, PageContainer } from '../components/ui.jsx'
import useDashboard from '../hooks/useDashboard.js'

const WeeklyActivityChart = lazy(
  () => import('../components/WeeklyActivityChart.jsx'),
)

const numberFormatter = new Intl.NumberFormat(undefined, {
  maximumFractionDigits: 2,
})

function formatHours(hours) {
  return `${numberFormatter.format(hours)} hr`
}

function formatMinutes(minutes) {
  if (minutes < 60) {
    return `${minutes} min`
  }
  return formatHours(minutes / 60)
}

function formatDate(value, options = { month: 'short', day: 'numeric' }) {
  return new Date(`${value}T12:00:00`).toLocaleDateString(undefined, options)
}

function ProgressBar({ value, label }) {
  const boundedValue = Math.max(0, Math.min(100, value))
  return (
    <div
      aria-label={label}
      aria-valuemax={100}
      aria-valuemin={0}
      aria-valuenow={boundedValue}
      className="progress-bar"
      role="progressbar"
    >
      <span style={{ width: `${boundedValue}%` }} />
    </div>
  )
}

function SectionHeading({ title, description, action }) {
  return (
    <div className="section-heading">
      <div>
        <h2>{title}</h2>
        {description && <p>{description}</p>}
      </div>
      {action}
    </div>
  )
}

function DashboardLoading() {
  return (
    <PageContainer className="dashboard">
      <div className="dashboard-state-card">
        <LoadingIndicator label="Loading your dashboard" />
      </div>
    </PageContainer>
  )
}

function DashboardError({ onRetry }) {
  return (
    <PageContainer className="dashboard">
      <Card className="dashboard-state-card" role="alert">
        <EmptyState
          icon={AlertCircle}
          title="Dashboard data could not be loaded"
          description="Check that the API is available, then try again."
          action={
            <Button icon={RotateCcw} onClick={onRetry} variant="secondary">
              Try again
            </Button>
          }
        />
      </Card>
    </PageContainer>
  )
}

function OverviewCard({ label, value, note, icon: Icon, tone }) {
  return (
    <Card className="summary-card">
      <div className={`summary-card__icon summary-card__icon--${tone}`}>
        <Icon aria-hidden="true" size={19} strokeWidth={1.8} />
      </div>
      <div className="summary-card__body">
        <p className="summary-card__label">{label}</p>
        <strong className="summary-card__value">{value}</strong>
        <span className="summary-card__note">{note}</span>
      </div>
    </Card>
  )
}

function DashboardPage() {
  const { status, data, retry } = useDashboard()

  if (status === 'loading') {
    return <DashboardLoading />
  }
  if (status === 'error' || !data) {
    return <DashboardError onRetry={retry} />
  }

  const { overview, current_phase: currentPhase, today, weekly, monthly } = data
  const todayProgress =
    today.planned_minutes > 0
      ? Math.min((today.actual_minutes / today.planned_minutes) * 100, 100)
      : 0

  return (
    <PageContainer className="dashboard">
      <header className="dashboard-heading">
        <div>
          <p className="eyebrow">Learning workspace</p>
          <h1>Your dashboard</h1>
          <p className="dashboard-heading__description">
            A clear view of your roadmap and study activity.
          </p>
        </div>
        <Badge>{formatDate(today.study_date, { weekday: 'long', month: 'long', day: 'numeric' })}</Badge>
      </header>

      <section className="summary-grid dashboard-summary-grid" aria-label="Learning overview">
        <OverviewCard
          icon={BookOpen}
          label="Subjects"
          note={`${overview.completed_subjects} completed`}
          tone="blue"
          value={overview.total_subjects}
        />
        <OverviewCard
          icon={Target}
          label="Topics"
          note={`${overview.completed_topics} of ${overview.total_topics} completed`}
          tone="violet"
          value={overview.total_topics}
        />
        <OverviewCard
          icon={Clock3}
          label="Study time"
          note="Based on recorded study sessions"
          tone="amber"
          value={formatHours(overview.total_study_hours)}
        />
      </section>

      <section className="dashboard-progress-grid" aria-label="Roadmap progress">
        <Card className="overall-progress-card">
          <SectionHeading
            description="Calculated from completed topics across your roadmap."
            title="Overall roadmap progress"
          />
          <div className="overall-progress-card__value">
            <strong>{numberFormatter.format(overview.overall_progress_percent)}%</strong>
            <span>
              {overview.completed_topics} of {overview.total_topics} topics complete
            </span>
          </div>
          <ProgressBar
            label="Overall roadmap progress"
            value={overview.overall_progress_percent}
          />
        </Card>

        <Card className="current-phase-card">
          {currentPhase ? (
            <>
              <SectionHeading
                action={<Badge variant="blue">{currentPhase.status.replace('_', ' ')}</Badge>}
                description={`Phase ${currentPhase.display_order}`}
                title="Current learning phase"
              />
              <h3>{currentPhase.name}</h3>
              <div className="phase-progress__meta">
                <span>{currentPhase.completed_topics} of {currentPhase.total_topics} topics</span>
                <strong>{numberFormatter.format(currentPhase.progress_percent)}%</strong>
              </div>
              <ProgressBar
                label={`${currentPhase.name} progress`}
                value={currentPhase.progress_percent}
              />
            </>
          ) : (
            <EmptyState
              icon={Target}
              title="No current phase yet"
              description="Add phases and topics to see your active learning phase here."
              action={
                <Button as={Link} to="/roadmap" variant="secondary">
                  Open roadmap
                </Button>
              }
            />
          )}
        </Card>
      </section>

      <section className="dashboard-study-grid" aria-label="Study time">
        <Card className="today-study-card">
          <SectionHeading
            description={formatDate(today.study_date, { weekday: 'long', month: 'short', day: 'numeric' })}
            title="Today's study"
          />
          <div className="study-time-comparison">
            <div>
              <span>Actual</span>
              <strong>{formatMinutes(today.actual_minutes)}</strong>
            </div>
            <div className="study-time-comparison__separator" aria-hidden="true">/</div>
            <div>
              <span>Planned</span>
              <strong>{formatMinutes(today.planned_minutes)}</strong>
            </div>
          </div>
          <ProgressBar label="Today's planned study time completed" value={todayProgress} />
          <p className="today-study-card__note">
            {today.session_count === 0
              ? 'No study sessions recorded for today.'
              : `${today.session_count} ${today.session_count === 1 ? 'session' : 'sessions'} recorded`}
          </p>
        </Card>

        <Card className="activity-card dashboard-activity-card">
          <SectionHeading
            action={<Badge>Last 7 days</Badge>}
            description={`${formatMinutes(weekly.actual_minutes)} actual of ${formatMinutes(weekly.planned_minutes)} planned`}
            title="Weekly study activity"
          />
          <div className="activity-chart" aria-label="Weekly planned and actual study hours">
            <Suspense fallback={null}>
              <WeeklyActivityChart days={weekly.days} />
            </Suspense>
            {weekly.session_count === 0 && (
              <div className="activity-chart__empty">
                <EmptyState
                  icon={CalendarDays}
                  title="No study activity this week"
                  description="Your chart will update when study sessions are recorded."
                />
              </div>
            )}
          </div>
        </Card>

        <Card className="monthly-study-card">
          <SectionHeading
            description={formatDate(monthly.start_date, { month: 'long', year: 'numeric' })}
            title="This month"
          />
          <div className="monthly-study-card__value">{formatMinutes(monthly.actual_minutes)}</div>
          <p>Actual study time</p>
          <div className="monthly-study-card__details">
            <span>Planned</span>
            <strong>{formatMinutes(monthly.planned_minutes)}</strong>
          </div>
          <div className="monthly-study-card__details">
            <span>Sessions</span>
            <strong>{monthly.session_count}</strong>
          </div>
        </Card>
      </section>

      <section className="dashboard-panels-grid">
        <Card className="dashboard-panel">
          <SectionHeading
            action={<Badge>{data.phases.length} phases</Badge>}
            description="Completion is based on topics within each phase."
            title="Phase progress"
          />
          {data.phases.length === 0 ? (
            <EmptyState
              icon={Target}
              title="No phases to show"
              description="Your phase progress will appear once your roadmap is set up."
            />
          ) : (
            <div className="progress-list">
              {data.phases.map((phase) => (
                <div className="progress-list__item" key={phase.phase_id}>
                  <div className="progress-list__heading">
                    <span>{phase.name}</span>
                    <strong>{numberFormatter.format(phase.progress_percent)}%</strong>
                  </div>
                  <ProgressBar
                    label={`${phase.name} progress`}
                    value={phase.progress_percent}
                  />
                  <small>{phase.completed_topics} of {phase.total_topics} topics</small>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card className="dashboard-panel">
          <SectionHeading
            action={<Badge>{data.subjects.length} subjects</Badge>}
            description="Subject completion is calculated from its topics."
            title="Subject progress"
          />
          {data.subjects.length === 0 ? (
            <EmptyState
              icon={BookOpen}
              title="No subjects to show"
              description="Add subjects to your roadmap to track their progress here."
            />
          ) : (
            <div className="progress-list progress-list--subjects">
              {data.subjects.slice(0, 6).map((subject) => (
                <div className="progress-list__item" key={subject.subject_id}>
                  <div className="progress-list__heading">
                    <span>{subject.name}</span>
                    <strong>{numberFormatter.format(subject.progress_percent)}%</strong>
                  </div>
                  <ProgressBar
                    label={`${subject.name} progress`}
                    value={subject.progress_percent}
                  />
                  <small>{subject.phase_name} · {subject.completed_topics} of {subject.total_topics} topics</small>
                </div>
              ))}
            </div>
          )}
        </Card>
      </section>

      <section className="dashboard-panels-grid dashboard-lists-grid">
        <Card className="dashboard-panel">
          <SectionHeading
            action={<Badge>{data.recent_activities.length} recent</Badge>}
            description="Latest updates from your learning workspace."
            title="Recent activity"
          />
          {data.recent_activities.length === 0 ? (
            <EmptyState
              icon={CheckCircle2}
              title="No recent activity"
              description="Updates will appear here as you work through your learning plan."
            />
          ) : (
            <div className="dashboard-item-list">
              {data.recent_activities.map((activity) => (
                <div className="dashboard-list-item" key={activity.id}>
                  <span className="dashboard-list-item__icon dashboard-list-item__icon--activity">
                    <CheckCircle2 aria-hidden="true" size={16} />
                  </span>
                  <span className="dashboard-list-item__copy">
                    <strong>{activity.summary}</strong>
                    <small>{activity.event_type.replaceAll('_', ' ')}</small>
                  </span>
                  <time dateTime={activity.occurred_at}>
                    {new Date(activity.occurred_at).toLocaleDateString(undefined, {
                      month: 'short',
                      day: 'numeric',
                    })}
                  </time>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card className="dashboard-panel">
          <SectionHeading
            action={<Badge>{data.upcoming_tasks.length} upcoming</Badge>}
            description="Assignments and revisions due today or later."
            title="Upcoming tasks"
          />
          {data.upcoming_tasks.length === 0 ? (
            <EmptyState
              icon={CalendarDays}
              title="Nothing coming up"
              description="Upcoming assignments and revisions will appear here."
            />
          ) : (
            <div className="dashboard-item-list">
              {data.upcoming_tasks.map((task) => (
                <div className="dashboard-list-item" key={`${task.task_type}-${task.id}`}>
                  <span className="dashboard-list-item__icon dashboard-list-item__icon--task">
                    {task.task_type === 'revision'
                      ? <RotateCcw aria-hidden="true" size={16} />
                      : <FolderKanban aria-hidden="true" size={16} />}
                  </span>
                  <span className="dashboard-list-item__copy">
                    <strong>{task.title}</strong>
                    <small>{task.subject_name}{task.status ? ` · ${task.status.replaceAll('_', ' ')}` : ''}</small>
                  </span>
                  <time dateTime={task.due_date}>{formatDate(task.due_date)}</time>
                </div>
              ))}
            </div>
          )}
        </Card>
      </section>
    </PageContainer>
  )
}

export default DashboardPage
