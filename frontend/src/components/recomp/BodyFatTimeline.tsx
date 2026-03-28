import {
  ComposedChart,
  Area,
  Line,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from 'recharts';

interface BodyFatTimelineProps {
  dates: string[];
  bodyFatPct: (number | null)[];
  bodyFatPct7d: (number | null)[];
  goal?: number;
  daysToGoal?: number | null;
}

export default function BodyFatTimeline({
  dates,
  bodyFatPct,
  bodyFatPct7d,
  goal,
  daysToGoal,
}: BodyFatTimelineProps) {
  const chartData = dates.map((date, i) => ({
    date,
    bodyFat: bodyFatPct[i],
    bodyFat7d: bodyFatPct7d[i],
  }));

  const gradientId = 'bodyFatGradient';

  return (
    <div
      className="rounded-xl p-4 border"
      style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
    >
      <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
        Body Fat % Timeline
      </h3>
      <ResponsiveContainer width="100%" height={280}>
        <ComposedChart data={chartData} margin={{ top: 10, right: 20, bottom: 10, left: 0 }}>
          <defs>
            <linearGradient id={gradientId} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#ff4d6a" stopOpacity={0.4} />
              <stop offset="100%" stopColor="#22d37a" stopOpacity={0.05} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--grid)" />
          <XAxis
            dataKey="date"
            tick={{ fill: 'var(--sub)', fontSize: 11 }}
            tickFormatter={(val: string) => {
              const d = new Date(val);
              return `${d.getMonth() + 1}/${d.getDate()}`;
            }}
            stroke="var(--border)"
          />
          <YAxis
            tick={{ fill: 'var(--sub)', fontSize: 11 }}
            stroke="var(--border)"
            domain={['auto', 'auto']}
            tickFormatter={(val: number) => `${val.toFixed(1)}%`}
          />
          <Tooltip
            contentStyle={{
              background: 'var(--card)',
              border: '1px solid var(--border)',
              borderRadius: 8,
              color: 'var(--text)',
              fontSize: 12,
            }}
            labelFormatter={((label: unknown) => {
              const d = new Date(String(label));
              return d.toLocaleDateString('en-US', {
                month: 'short',
                day: 'numeric',
                year: 'numeric',
              });
            }) as never}
            formatter={((value: unknown) =>
              value != null ? [`${Number(value).toFixed(1)}%`, ''] : ['—', '']
            ) as never}
          />
          {/* Area with gradient fill */}
          <Area
            type="monotone"
            dataKey="bodyFat7d"
            fill={`url(#${gradientId})`}
            stroke="none"
            connectNulls
          />
          {/* Goal reference line */}
          {goal != null && (
            <ReferenceLine
              y={goal}
              stroke="#22d37a"
              strokeDasharray="6 3"
              strokeWidth={1.5}
              label={{
                value: `Goal: ${goal}%`,
                fill: '#22d37a',
                fontSize: 11,
                position: 'insideTopRight',
              }}
            />
          )}
          {/* Scatter dots for actual data */}
          <Scatter
            dataKey="bodyFat"
            fill="#ff4d6a"
            fillOpacity={0.5}
            r={3}
            name="Body Fat %"
          />
          {/* 7-day average line */}
          <Line
            type="monotone"
            dataKey="bodyFat7d"
            stroke="#ff8c42"
            strokeWidth={2}
            dot={false}
            connectNulls
            name="7d Avg"
          />
        </ComposedChart>
      </ResponsiveContainer>
      {daysToGoal != null && goal != null && (
        <div
          className="mt-2 text-xs text-center px-3 py-1.5 rounded-lg"
          style={{ background: '#22d37a12', color: '#22d37a' }}
        >
          At current rate, you'll reach <strong>{goal}%</strong> body fat in{' '}
          <strong>{daysToGoal} days</strong>{' '}
          (~{Math.round(daysToGoal / 30)} months)
        </div>
      )}
    </div>
  );
}
