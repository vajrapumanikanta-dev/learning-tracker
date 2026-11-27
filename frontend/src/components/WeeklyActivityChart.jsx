import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

function WeeklyActivityChart({ days }) {
  const chartData = days.map((day) => ({
    label: new Date(`${day.study_date}T12:00:00`).toLocaleDateString(undefined, {
      weekday: 'short',
    }),
    plannedHours: day.planned_minutes / 60,
    actualHours: day.actual_minutes / 60,
  }))

  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={chartData} margin={{ top: 8, right: 4, bottom: 0, left: -18 }}>
        <CartesianGrid stroke="#eceef3" strokeDasharray="3 4" vertical={false} />
        <XAxis
          axisLine={false}
          dataKey="label"
          tick={{ fill: '#8e96a6', fontSize: 10 }}
          tickLine={false}
        />
        <YAxis
          axisLine={false}
          tick={{ fill: '#a3a9b5', fontSize: 9 }}
          tickFormatter={(value) => `${value}h`}
          tickLine={false}
          width={38}
        />
        <Tooltip
          formatter={(value, name) => [
            `${Number(value).toFixed(1)} h`,
            name === 'plannedHours' ? 'Planned' : 'Actual',
          ]}
          labelStyle={{ color: '#30394c', fontWeight: 600 }}
          contentStyle={{
            border: '1px solid #e8ebf1',
            borderRadius: 9,
            boxShadow: '0 4px 14px rgb(22 34 66 / 8%)',
            fontSize: 11,
          }}
        />
        <Legend
          formatter={(value) => (value === 'plannedHours' ? 'Planned' : 'Actual')}
          iconType="circle"
          wrapperStyle={{ fontSize: 10, paddingTop: 8 }}
        />
        <Bar
          dataKey="plannedHours"
          fill="#c6c3f4"
          isAnimationActive={false}
          radius={[4, 4, 0, 0]}
        />
        <Bar
          dataKey="actualHours"
          fill="#6d63d8"
          isAnimationActive={false}
          radius={[4, 4, 0, 0]}
        />
      </BarChart>
    </ResponsiveContainer>
  )
}

export default WeeklyActivityChart
