import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
  ReferenceArea,
  ReferenceLine,
} from 'recharts';

interface TrainingLoadChartProps {
  dates: string[];
  workout_load: (number | null)[];
  acwr: (number | null)[];
  acwr_acute: (number | null)[];
  acwr_chronic: (number | null)[];
}

interface LoadDataPoint {
  date: string;
  workout_load: number | null;
}

interface AcwrDataPoint {
  date: string;
  acwr: number | null;
  acute: number | null;
  chronic: number | null;
}

export default function TrainingLoadChart({
  dates,
  workout_load,
  acwr,
  acwr_acute,
  acwr_chronic,
}: TrainingLoadChartProps) {
  const loadData: LoadDataPoint[] = dates
    .map((d, i) => ({
      date: d,
      workout_load: workout_load[i],
    }))
    .filter((p) => p.workout_load != null);

  const acwrData: AcwrDataPoint[] = dates
    .map((d, i) => ({
      date: d,
      acwr: acwr[i],
      acute: acwr_acute[i],
      chronic: acwr_chronic[i],
    }))
    .filter((p) => p.acwr != null || p.acute != null || p.chronic != null);

  return (
    <div
      className="rounded-xl p-4 border"
      style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
    >
      <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
        Training Load
      </h3>

      {/* Daily Workout Load */}
      <div className="mb-4">
        <div className="flex items-center gap-2 mb-1">
          <div
            className="rounded-full"
            style={{ width: 8, height: 8, background: '#ff8c42' }}
          />
          <span className="text-xs font-medium" style={{ color: 'var(--sub)' }}>
            Daily Workout Load
          </span>
        </div>
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={loadData} margin={{ top: 4, right: 8, bottom: 0, left: -16 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--grid)" />
            <XAxis
              dataKey="date"
              tick={{ fontSize: 10, fill: 'var(--sub)' }}
              tickLine={false}
              axisLine={false}
              minTickGap={40}
            />
            <YAxis
              tick={{ fontSize: 10, fill: 'var(--sub)' }}
              tickLine={false}
              axisLine={false}
              width={50}
            />
            <Tooltip
              contentStyle={{
                background: 'var(--card)',
                border: '1px solid var(--border)',
                borderRadius: 8,
                fontSize: 12,
              }}
              labelStyle={{ color: 'var(--sub)' }}
            />
            <Bar
              dataKey="workout_load"
              fill="#ff8c42"
              radius={[3, 3, 0, 0]}
              name="Workout Load"
              opacity={0.85}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* ACWR Chart */}
      <div>
        <div className="flex items-center gap-2 mb-1">
          <div
            className="rounded-full"
            style={{ width: 8, height: 8, background: '#ffd166' }}
          />
          <span className="text-xs font-medium" style={{ color: 'var(--sub)' }}>
            Acute:Chronic Workload Ratio
          </span>
        </div>
        <ResponsiveContainer width="100%" height={200}>
          <LineChart data={acwrData} margin={{ top: 4, right: 8, bottom: 0, left: -16 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--grid)" />
            <XAxis
              dataKey="date"
              tick={{ fontSize: 10, fill: 'var(--sub)' }}
              tickLine={false}
              axisLine={false}
              minTickGap={40}
            />
            <YAxis
              tick={{ fontSize: 10, fill: 'var(--sub)' }}
              tickLine={false}
              axisLine={false}
              width={50}
              domain={[0, 2.5]}
            />
            <Tooltip
              contentStyle={{
                background: 'var(--card)',
                border: '1px solid var(--border)',
                borderRadius: 8,
                fontSize: 12,
              }}
              labelStyle={{ color: 'var(--sub)' }}
              formatter={((value: unknown, name: unknown) => [
                Number(value).toFixed(2),
                name,
              ]) as never}
            />
            {/* Colored zones */}
            <ReferenceArea
              y1={0}
              y2={0.8}
              fill="#4f9eff"
              fillOpacity={0.08}
              label={{
                value: 'Undertrained',
                position: 'insideTopLeft',
                style: { fontSize: 9, fill: '#4f9eff' },
              }}
            />
            <ReferenceArea
              y1={0.8}
              y2={1.3}
              fill="#22d37a"
              fillOpacity={0.08}
              label={{
                value: 'Optimal',
                position: 'insideTopLeft',
                style: { fontSize: 9, fill: '#22d37a' },
              }}
            />
            <ReferenceArea
              y1={1.5}
              y2={2.5}
              fill="#ff4d6a"
              fillOpacity={0.08}
              label={{
                value: 'Injury Risk',
                position: 'insideTopLeft',
                style: { fontSize: 9, fill: '#ff4d6a' },
              }}
            />
            {/* Reference lines for thresholds */}
            <ReferenceLine y={0.8} stroke="#4f9eff" strokeDasharray="3 3" strokeOpacity={0.5} />
            <ReferenceLine y={1.3} stroke="#22d37a" strokeDasharray="3 3" strokeOpacity={0.5} />
            <ReferenceLine y={1.5} stroke="#ff4d6a" strokeDasharray="3 3" strokeOpacity={0.5} />

            <Line
              dataKey="acwr"
              type="monotone"
              stroke="#ffd166"
              strokeWidth={2}
              dot={{ r: 2, fill: '#ffd166' }}
              name="ACWR"
              connectNulls
            />
            <Line
              dataKey="acute"
              type="monotone"
              stroke="#ff8c42"
              strokeWidth={1.5}
              strokeDasharray="4 2"
              dot={false}
              name="Acute Load"
              connectNulls
            />
            <Line
              dataKey="chronic"
              type="monotone"
              stroke="#9b7fea"
              strokeWidth={1.5}
              strokeDasharray="4 2"
              dot={false}
              name="Chronic Load"
              connectNulls
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
