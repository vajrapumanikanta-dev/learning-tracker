import { useEffect, useMemo, useState } from 'react'
import {
  ArrowLeft,
  ArrowRight,
  CalendarDays,
  ClipboardCheck,
  Plus,
  RotateCcw,
  Timer,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { fetchCalendarEvents } from '../api/calendar.js'
import { Button, Card, EmptyState, LoadingIndicator, PageContainer } from '../components/ui.jsx'
import { PageHeading } from './LearningManagementShared.jsx'

const viewOptions = ['month', 'week', 'day']

function localDate(value = new Date()) {
  const year = value.getFullYear()
  const month = String(value.getMonth() + 1).padStart(2, '0')
  const day = String(value.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function shiftDate(value, days) {
  const shifted = new Date(value)
  shifted.setDate(shifted.getDate() + days)
  return shifted
}

function mondayStart(value) {
  const start = new Date(value)
  start.setDate(start.getDate() - ((start.getDay() + 6) % 7))
  start.setHours(0, 0, 0, 0)
  return start
}

function rangeFor(value, view) {
  if (view === 'day') return [localDate(value), localDate(value)]
  if (view === 'week') {
    const start = mondayStart(value)
    return [localDate(start), localDate(shiftDate(start, 6))]
  }
  const first = new Date(value.getFullYear(), value.getMonth(), 1)
  const start = mondayStart(first)
  return [localDate(start), localDate(shiftDate(start, 41))]
}

function formatLongDate(value) {
  return new Date(`${value}T12:00:00`).toLocaleDateString(undefined, {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
    year: 'numeric',
  })
}

function eventPath(event) {
  if (event.event_type === 'study_session') return `/study-history/${event.id}`
  if (event.event_type === 'revision') return `/revisions/${event.id}`
  return `/assignments/${event.id}`
}

function eventLabel(type) {
  if (type === 'study_session') return 'Study session'
  return type === 'revision' ? 'Revision' : 'Assignment deadline'
}

function EventLink({ event, compact = false }) {
  return (
    <Link
      className={`calendar-event calendar-event--${event.event_type}${compact ? ' calendar-event--compact' : ''}`}
      title={`${eventLabel(event.event_type)}: ${event.title}`}
      to={eventPath(event)}
    >
      <span className="calendar-event__type">{eventLabel(event.event_type)}</span>
      {event.start_time && <time>{event.start_time.slice(0, 5)} </time>}
      <strong>{event.title}</strong>
      {!compact && <small>{event.subject_name}{event.topic_name ? ` · ${event.topic_name}` : ''}</small>}
    </Link>
  )
}

function CalendarPage() {
  const [currentDate, setCurrentDate] = useState(() => new Date())
  const [view, setView] = useState('month')
  const [events, setEvents] = useState([])
  const [todayEvents, setTodayEvents] = useState([])
  const [upcomingEvents, setUpcomingEvents] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [selectedDate, setSelectedDate] = useState(() => localDate())
  const [dateFrom, dateTo] = rangeFor(currentDate, view)
  const today = localDate()

  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      setLoading(true)
      setError('')
      try {
        const [calendar, todayWindow, upcomingWindow] = await Promise.all([
          fetchCalendarEvents(dateFrom, dateTo, controller.signal),
          dateFrom <= today && dateTo >= today
            ? Promise.resolve(null)
            : fetchCalendarEvents(today, today, controller.signal),
          dateFrom <= today && dateTo >= localDate(shiftDate(new Date(), 30))
            ? Promise.resolve(null)
            : fetchCalendarEvents(today, localDate(shiftDate(new Date(), 30)), controller.signal),
        ])
        const extraTodayEvents = todayWindow?.events || []
        setEvents(calendar.events)
        setTodayEvents(
          dateFrom <= today && dateTo >= today
            ? calendar.events.filter((event) => event.event_date === today)
            : extraTodayEvents,
        )
        const windowEvents = upcomingWindow?.events || calendar.events
        setUpcomingEvents(
          windowEvents
            .filter(
              (event) =>
                event.event_date >= today &&
                (event.event_type === 'assignment' || event.event_type === 'revision'),
            )
            .sort((a, b) => a.event_date.localeCompare(b.event_date))
            .slice(0, 6),
        )
      } catch (loadError) {
        if (loadError.name !== 'CanceledError') {
          setError(loadError.response?.data?.error?.message || 'Calendar events could not be loaded.')
        }
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }
    load()
    return () => controller.abort()
  }, [dateFrom, dateTo, today])

  const eventsByDate = useMemo(() => {
    const grouped = new Map()
    for (const event of events) {
      const current = grouped.get(event.event_date) || []
      current.push(event)
      grouped.set(event.event_date, current)
    }
    return grouped
  }, [events])

  const monthCells = useMemo(() => {
    const [start] = rangeFor(currentDate, 'month')
    return Array.from({ length: 42 }, (_, index) => {
      const dateValue = shiftDate(new Date(`${start}T12:00:00`), index)
      return {
        date: localDate(dateValue),
        inMonth: dateValue.getMonth() === currentDate.getMonth(),
      }
    })
  }, [currentDate])

  function navigateDate(direction) {
    if (view === 'month') {
      setCurrentDate((value) => new Date(value.getFullYear(), value.getMonth() + direction, 1))
      return
    }
    setCurrentDate((value) => shiftDate(value, direction * (view === 'week' ? 7 : 1)))
  }

  const heading = view === 'month'
    ? currentDate.toLocaleDateString(undefined, { month: 'long', year: 'numeric' })
    : view === 'week'
      ? `${formatLongDate(dateFrom)} - ${formatLongDate(dateTo)}`
      : formatLongDate(localDate(currentDate))

  return (
    <PageContainer className="stage9-page calendar-page">
      <PageHeading
        title="Calendar"
        description="See study sessions, revision plans, and assignment deadlines together."
      >
        <div className="stage9-quick-actions">
          <Button as={Link} icon={Plus} state={{ openCreate: true }} to="/revisions?new=1" variant="secondary">
            Add revision
          </Button>
          <Button as={Link} icon={Plus} state={{ openCreate: true }} to="/assignments?new=1">
            Add assignment
          </Button>
        </div>
      </PageHeading>

      <div className="calendar-summary">
        <Card><Timer aria-hidden="true" size={17} /><span>Study sessions</span><strong>{events.filter((event) => event.event_type === 'study_session').length}</strong></Card>
        <Card><RotateCcw aria-hidden="true" size={17} /><span>Revisions</span><strong>{events.filter((event) => event.event_type === 'revision').length}</strong></Card>
        <Card><ClipboardCheck aria-hidden="true" size={17} /><span>Deadlines</span><strong>{events.filter((event) => event.event_type === 'assignment').length}</strong></Card>
      </div>

      <Card className="calendar-toolbar">
        <div className="calendar-toolbar__date-actions">
          <button aria-label="Previous period" className="icon-button" onClick={() => navigateDate(-1)} type="button"><ArrowLeft size={17} /></button>
          <button aria-label="Next period" className="icon-button" onClick={() => navigateDate(1)} type="button"><ArrowRight size={17} /></button>
          <Button
            onClick={() => {
              const now = new Date()
              setCurrentDate(now)
              setSelectedDate(localDate(now))
            }}
            size="small"
            variant="secondary"
          >
            Today
          </Button>
          <h2>{heading}</h2>
        </div>
        <div aria-label="Calendar view" className="calendar-view-switch" role="group">
          {viewOptions.map((option) => (
            <button
              aria-pressed={view === option}
              className={view === option ? 'calendar-view-switch__active' : ''}
              key={option}
              onClick={() => setView(option)}
              type="button"
            >
              {option}
            </button>
          ))}
        </div>
      </Card>

      {loading ? (
        <Card className="learning-state"><LoadingIndicator label="Loading calendar events" /></Card>
      ) : error ? (
        <Card className="learning-state" role="alert">
          <EmptyState title="Calendar unavailable" description={error} />
        </Card>
      ) : (
        <div className="calendar-content">
          <Card className="calendar-main-card">
            {view === 'month' ? (
              <>
                <div className="calendar-month-grid calendar-month-grid--header" aria-hidden="true">
                  {['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((day) => <span key={day}>{day}</span>)}
                </div>
                <div className="calendar-month-grid">
                  {monthCells.map((cell) => {
                    const dayEvents = eventsByDate.get(cell.date) || []
                    return (
                      <button
                        aria-label={`${formatLongDate(cell.date)}, ${dayEvents.length} events`}
                        aria-pressed={selectedDate === cell.date}
                        className={[
                          'calendar-day-cell',
                          cell.inMonth ? '' : 'calendar-day-cell--outside',
                          cell.date === today ? 'calendar-day-cell--today' : '',
                          selectedDate === cell.date ? 'calendar-day-cell--selected' : '',
                        ].filter(Boolean).join(' ')}
                        key={cell.date}
                        onClick={() => {
                          setSelectedDate(cell.date)
                          setCurrentDate(new Date(`${cell.date}T12:00:00`))
                        }}
                        type="button"
                      >
                        <time dateTime={cell.date}>{Number(cell.date.slice(-2))}</time>
                        <span className="calendar-day-cell__events">
                          {dayEvents.slice(0, 3).map((event) => (
                            <span className={`calendar-dot calendar-dot--${event.event_type}`} key={`${event.event_type}-${event.id}`}>
                              {event.title}
                            </span>
                          ))}
                          {dayEvents.length > 3 && <small>+{dayEvents.length - 3} more</small>}
                        </span>
                      </button>
                    )
                  })}
                </div>
                <div className="calendar-selected-events">
                  <h3>{formatLongDate(selectedDate)}</h3>
                  {(eventsByDate.get(selectedDate) || []).length ? (
                    (eventsByDate.get(selectedDate) || []).map((event) => <EventLink event={event} key={`${event.event_type}-${event.id}`} />)
                  ) : <p>No events scheduled for this date.</p>}
                </div>
              </>
            ) : (
              <div className={view === 'week' ? 'calendar-week-grid' : 'calendar-day-list'}>
                {view === 'week'
                  ? Array.from({ length: 7 }, (_, index) => {
                      const [weekStart] = rangeFor(currentDate, 'week')
                      const day = localDate(shiftDate(new Date(`${weekStart}T12:00:00`), index))
                      const dayEvents = eventsByDate.get(day) || []
                      return (
                        <section className="calendar-week-column" key={day}>
                          <h3>{formatLongDate(day)}</h3>
                          {dayEvents.length
                            ? dayEvents.map((event) => <EventLink event={event} key={`${event.event_type}-${event.id}`} compact />)
                            : <p>No events</p>}
                        </section>
                      )
                    })
                  : (eventsByDate.get(localDate(currentDate)) || []).length
                    ? (eventsByDate.get(localDate(currentDate)) || []).map((event) => <EventLink event={event} key={`${event.event_type}-${event.id}`} />)
                    : <EmptyState icon={CalendarDays} title="No events today" description="Scheduled sessions and deadlines will appear here." />}
              </div>
            )}
          </Card>
          <aside className="calendar-aside">
            <Card className="calendar-aside-card">
              <h2>Today's events</h2>
              {todayEvents.length
                ? todayEvents.map((event) => <EventLink event={event} key={`${event.event_type}-${event.id}`} compact />)
                : <p>No events scheduled today.</p>}
            </Card>
            <Card className="calendar-aside-card">
              <h2>Upcoming deadlines</h2>
              {upcomingEvents.length
                ? upcomingEvents.map((event) => <EventLink event={event} key={`${event.event_type}-${event.id}`} compact />)
                : <p>No upcoming deadlines in the next 30 days.</p>}
            </Card>
            <Card className="calendar-legend">
              <h2>Event types</h2>
              <span><i className="calendar-legend__dot calendar-legend__dot--study" />Study session</span>
              <span><i className="calendar-legend__dot calendar-legend__dot--revision" />Revision</span>
              <span><i className="calendar-legend__dot calendar-legend__dot--assignment" />Assignment deadline</span>
            </Card>
          </aside>
        </div>
      )}
    </PageContainer>
  )
}

export default CalendarPage
