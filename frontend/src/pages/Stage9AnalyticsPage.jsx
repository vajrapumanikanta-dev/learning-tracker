import { useEffect, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { BarChart3, CalendarDays, Clock3, Flame, TrendingUp } from 'lucide-react'
import { fetchLearningAnalytics } from '../api/analytics.js'
import { Button, Card, EmptyState, LoadingIndicator, PageContainer } from '../components/ui.jsx'
import { PageHeading } from './LearningManagementShared.jsx'

const COLORS = ['#6d63d8', '#4b9b8a', '#e6a94b', '#4188bc', '#db7482', '#8c7bd7', '#6b9b55', '#8092a8']

function localDate(value = new Date()) {
  const year = value.getFullYear()
  const month = String(value.getMonth() + 1).padStart(2, '0')
  const day = String(value.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function dateDaysAgo(days) {
  const date = new Date()
  date.setDate(date.getDate() - days)
  return localDate(date)
}

function formatHours(minutes) {
  return `${(Number(minutes || 0) / 60).toFixed(1)} h`
}

function formatDate(value) {
  return new Date(`${value}T12:00:00`).toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
  })
}

function errorMessage(error) {
  return error.response?.data?.error?.message || 'Learning analytics could not be loaded.'
}

function ChartCard({ title, description, children, className = '' }) {
  return (
    <Card className={`analytics-chart-card ${className}`.trim()}>
      <header>
        <div>
          <h2>{title}</h2>
          {description && <p>{description}</p>}
        </div>
      </header>
      {children}
    </Card>
  )
}

function ChartEmpty({ text = 'No study data in this date range.' }) {
  return <div className="analytics-chart-empty"><EmptyState title="No data to chart" description={text} /></div>
}

function AnalyticsPage() {
  const [startDate, setStartDate] = useState(() => dateDaysAgo(29))
  const [endDate, setEndDate] = useState(() => localDate())
  const [data, setData] = useState(null)
  const [period, setPeriod] = useState('weekly')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    const request = window.setTimeout(async () => {
      setLoading(true)
      setError('')
      try {
        setData(await fetchLearningAnalytics(startDate, endDate, controller.signal))
      } catch (loadError) {
        if (loadError.name !== 'CanceledError') setError(errorMessage(loadError))
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }, 0)
    return () => {
      window.clearTimeout(request)
      controller.abort()
    }
  }, [endDate, refreshKey, startDate])

  const dailyChart = useMemo(
    () => (data?.daily || []).map((point) => ({
      ...point,
      label: formatDate(point.study_date),
      planned_hours: point.planned_minutes / 60,
      actual_hours: point.actual_minutes / 60,
    })),
    [data],
  )
  const periodData = useMemo(
    () => (data?.[period] || []).map((point) => ({
      ...point,
      label: period === 'weekly'
        ? `Week of ${formatDate(point.start_date)}`
        : new Date(`${point.start_date}T12:00:00`).toLocaleDateString(undefined, { month: 'short', year: 'numeric' }),
      planned_hours: point.planned_minutes / 60,
      actual_hours: point.actual_minutes / 60,
    })),
    [data, period],
  )
  const hasStudy = Boolean(data?.summary.session_count)
  const activityData = (data?.activities || []).filter((item) => item.actual_minutes > 0)
  const subjectData = (data?.subjects || []).filter((item) => item.actual_minutes > 0)

  function applyPreset(days) {
    setStartDate(dateDaysAgo(days - 1))
    setEndDate(localDate())
  }

  return (
    <PageContainer className="stage9-page analytics-page">
      <PageHeading
        title="Learning Analytics"
        description="Understand study patterns and syllabus progress from saved learning records."
      >
        <div className="analytics-date-controls">
          <label>
            <span>From</span>
            <input onChange={(event) => setStartDate(event.target.value)} type="date" value={startDate} />
          </label>
          <label>
            <span>To</span>
            <input onChange={(event) => setEndDate(event.target.value)} type="date" value={endDate} />
          </label>
          <div className="analytics-presets" aria-label="Date range presets">
            {[30, 90, 365].map((days) => (
              <button key={days} onClick={() => applyPreset(days)} type="button">{days}d</button>
            ))}
          </div>
        </div>
      </PageHeading>

      {loading ? (
        <Card className="learning-state"><LoadingIndicator label="Loading analytics" /></Card>
      ) : error ? (
        <Card className="learning-state" role="alert">
          <EmptyState title="Analytics unavailable" description={error} />
          <Button onClick={() => setRefreshKey((current) => current + 1)} variant="secondary">Try again</Button>
        </Card>
      ) : data ? (
        <>
          <div className="analytics-stat-grid">
            <Card className="analytics-stat-card">
              <span className="analytics-stat-card__icon"><Clock3 size={18} /></span>
              <p>Actual study time</p>
              <strong>{formatHours(data.summary.total_actual_minutes)}</strong>
              <small>Planned {formatHours(data.summary.total_planned_minutes)}</small>
            </Card>
            <Card className="analytics-stat-card">
              <span className="analytics-stat-card__icon"><CalendarDays size={18} /></span>
              <p>Study sessions</p>
              <strong>{data.summary.session_count}</strong>
              <small>{data.summary.active_study_days} active study days</small>
            </Card>
            <Card className="analytics-stat-card">
              <span className="analytics-stat-card__icon"><TrendingUp size={18} /></span>
              <p>Daily average</p>
              <strong>{formatHours(data.summary.average_daily_study_minutes)}</strong>
              <small>Average across each calendar day in range</small>
            </Card>
            <Card className="analytics-stat-card">
              <span className="analytics-stat-card__icon"><Flame size={18} /></span>
              <p>Study streak</p>
              <strong>{data.summary.current_streak_days} days</strong>
              <small>Longest in range: {data.summary.longest_streak_days} days</small>
            </Card>
            <Card className="analytics-stat-card">
              <span className="analytics-stat-card__icon"><BarChart3 size={18} /></span>
              <p>Weekly consistency</p>
              <strong>{data.summary.weekly_consistency_percent}%</strong>
              <small>Active days divided by calendar days</small>
            </Card>
          </div>

          <div className="analytics-chart-grid">
            <ChartCard
              className="analytics-chart-card--wide"
              description="Recorded actual and planned study minutes by date."
              title="Daily study time"
            >
              {hasStudy ? (
                <div className="analytics-chart">
                  <ResponsiveContainer height="100%" width="100%">
                    <LineChart data={dailyChart} margin={{ top: 8, right: 12, bottom: 0, left: -10 }}>
                      <CartesianGrid stroke="#eceef3" strokeDasharray="3 4" vertical={false} />
                      <XAxis dataKey="label" axisLine={false} tickLine={false} minTickGap={22} tick={{ fontSize: 10, fill: '#8e96a6' }} />
                      <YAxis axisLine={false} tickLine={false} tickFormatter={(value) => `${value}h`} tick={{ fontSize: 10, fill: '#8e96a6' }} />
                      <Tooltip formatter={(value) => [`${Number(value).toFixed(2)} h`]} />
                      <Legend />
                      <Line dataKey="actual_hours" name="Actual" stroke="#6d63d8" strokeWidth={2.5} dot={false} />
                      <Line dataKey="planned_hours" name="Planned" stroke="#4b9b8a" strokeWidth={2} dot={false} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              ) : <ChartEmpty />}
            </ChartCard>

            <ChartCard
              description="Compare actual study time with planned time."
              title="Planned vs actual"
            >
              {hasStudy ? (
                <div className="analytics-chart">
                  <ResponsiveContainer height="100%" width="100%">
                    <BarChart data={dailyChart} margin={{ top: 8, right: 5, bottom: 0, left: -15 }}>
                      <CartesianGrid stroke="#eceef3" strokeDasharray="3 4" vertical={false} />
                      <XAxis dataKey="label" axisLine={false} tickLine={false} minTickGap={18} tick={{ fontSize: 9, fill: '#8e96a6' }} />
                      <YAxis axisLine={false} tickLine={false} tickFormatter={(value) => `${value}h`} tick={{ fontSize: 9, fill: '#8e96a6' }} />
                      <Tooltip formatter={(value) => [`${Number(value).toFixed(2)} h`]} />
                      <Legend />
                      <Bar dataKey="planned_hours" name="Planned" fill="#b9b4ed" radius={[3, 3, 0, 0]} />
                      <Bar dataKey="actual_hours" name="Actual" fill="#6d63d8" radius={[3, 3, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : <ChartEmpty />}
            </ChartCard>

            <ChartCard
              description="Aggregate saved durations by week or month."
              title="Study time by period"
            >
              <div className="analytics-period-switch">
                {['weekly', 'monthly'].map((value) => (
                  <button
                    aria-pressed={period === value}
                    className={period === value ? 'analytics-period-switch__active' : ''}
                    key={value}
                    onClick={() => setPeriod(value)}
                    type="button"
                  >
                    {value}
                  </button>
                ))}
              </div>
              {periodData.some((item) => item.actual_minutes > 0) ? (
                <div className="analytics-chart">
                  <ResponsiveContainer height="100%" width="100%">
                    <BarChart data={periodData} margin={{ top: 8, right: 6, bottom: 0, left: -14 }}>
                      <CartesianGrid stroke="#eceef3" strokeDasharray="3 4" vertical={false} />
                      <XAxis dataKey="label" axisLine={false} tickLine={false} tick={{ fontSize: 9, fill: '#8e96a6' }} />
                      <YAxis axisLine={false} tickLine={false} tickFormatter={(value) => `${value}h`} tick={{ fontSize: 9, fill: '#8e96a6' }} />
                      <Tooltip formatter={(value) => [`${Number(value).toFixed(2)} h`]} />
                      <Bar dataKey="actual_hours" name="Actual" fill="#4b9b8a" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : <ChartEmpty />}
            </ChartCard>

            <ChartCard
              description="Actual minutes and session count for each subject."
              title="Study time by subject"
            >
              {subjectData.length ? (
                <div className="analytics-chart analytics-chart--pie">
                  <ResponsiveContainer height="100%" width="100%">
                    <PieChart>
                      <Pie data={subjectData} dataKey="actual_minutes" nameKey="subject_name" innerRadius={45} outerRadius={85} paddingAngle={3}>
                        {subjectData.map((item, index) => <Cell key={item.subject_id} fill={COLORS[index % COLORS.length]} />)}
                      </Pie>
                      <Tooltip
                        formatter={(value, _name, item) => [
                          `${formatHours(value)} | ${item.payload.session_count} sessions`,
                        ]}
                      />
                      <Legend />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              ) : <ChartEmpty />}
            </ChartCard>

            <ChartCard
              description="Actual minutes across the eight supported study activity types."
              title="Time by activity"
            >
              {activityData.length ? (
                <div className="analytics-chart analytics-chart--pie">
                  <ResponsiveContainer height="100%" width="100%">
                    <PieChart>
                      <Pie data={activityData} dataKey="actual_minutes" nameKey="activity_type" innerRadius={45} outerRadius={85} paddingAngle={3}>
                        {activityData.map((item, index) => <Cell key={item.activity_type} fill={COLORS[index % COLORS.length]} />)}
                      </Pie>
                      <Tooltip formatter={(value) => [formatHours(value)]} />
                      <Legend />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              ) : <ChartEmpty />}
            </ChartCard>

            <ChartCard
              className="analytics-chart-card--wide"
              description="Topic completion is based only on completed topics, not time studied."
              title="Syllabus progress by subject"
            >
              {data.subjects.length ? (
                <div className="analytics-chart analytics-chart--progress">
                  <ResponsiveContainer height="100%" width="100%">
                    <BarChart data={data.subjects} layout="vertical" margin={{ top: 4, right: 20, bottom: 0, left: 18 }}>
                      <CartesianGrid stroke="#eceef3" strokeDasharray="3 4" horizontal={false} />
                      <XAxis type="number" domain={[0, 100]} unit="%" axisLine={false} tickLine={false} tick={{ fontSize: 10, fill: '#8e96a6' }} />
                      <YAxis type="category" dataKey="subject_name" width={110} axisLine={false} tickLine={false} tick={{ fontSize: 10, fill: '#555d6e' }} />
                      <Tooltip formatter={(value, _name, item) => [`${value}% (${item.payload.completed_topics}/${item.payload.total_topics} topics)`]} />
                      <Bar dataKey="completion_percent" name="Completed topics" fill="#6d63d8" radius={[0, 5, 5, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : <ChartEmpty text="Add subjects and topics to see syllabus progress." />}
            </ChartCard>
          </div>

          <Card className="analytics-rules">
            <h2>How these metrics are calculated</h2>
            <ul>
              <li>Actual and planned study time are summed from saved study sessions in the selected date range.</li>
              <li>Daily average divides actual minutes by every calendar day in the selected range, including days with no sessions.</li>
              <li>An active study day has at least one saved session with more than zero actual minutes. Current streak ends today; longest streak is calculated within the selected range.</li>
              <li>Weekly consistency is active study days divided by all calendar days in the selected range.</li>
              <li>Subject syllabus completion uses completed topics divided by all topics for that subject, independently of study time.</li>
            </ul>
          </Card>
        </>
      ) : null}
    </PageContainer>
  )
}

export default AnalyticsPage
