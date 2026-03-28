import { useMemo } from 'react';
import {
  BarChart,
  Bar,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import type { WellnessData } from '../../types/metrics';

const tooltipStyle = {
  contentStyle: {
    background: 'var(--panel)',
    border: '1px solid var(--border)',
    borderRadius: 8,
    fontSize: 12,
    color: 'var(--text)',
  },
  itemStyle: { color: 'var(--text)' },
  labelStyle: { color: 'var(--sub)' },
};

function MiniBarChart({
  dates,
  values,
  label,
  color,
}: {
  dates: string[];
  values: (number | null)[];
  label: string;
  color: string;
}) {
  const data = useMemo(
    () => dates.map((d, i) => ({ date: d, value: values[i] })),
    [dates, values],
  );

  return (
    <div className="flex-1 min-w-0">
      <span className="text-xs font-medium block mb-1" style={{ color: 'var(--text)' }}>
        {label}
      </span>
      <ResponsiveContainer width="100%" height={200}>
        <BarChart data={data}>
          <XAxis
            dataKey="date"
            tick={{ fill: 'var(--sub)', fontSize: 9 }}
            tickLine={false}
            axisLine={{ stroke: 'var(--border)' }}
          />
          <YAxis
            tick={{ fill: 'var(--sub)', fontSize: 10 }}
            tickLine={false}
            axisLine={false}
            width={40}
          />
          <Tooltip {...tooltipStyle} />
          <Bar dataKey="value" fill={color} radius={[2, 2, 0, 0]} opacity={0.8} name={label} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

function MiniAreaChart({
  dates,
  values,
  label,
  color,
}: {
  dates: string[];
  values: (number | null)[];
  label: string;
  color: string;
}) {
  const data = useMemo(
    () => dates.map((d, i) => ({ date: d, value: values[i] })),
    [dates, values],
  );

  return (
    <div className="flex-1 min-w-0">
      <span className="text-xs font-medium block mb-1" style={{ color: 'var(--text)' }}>
        {label}
      </span>
      <ResponsiveContainer width="100%" height={200}>
        <AreaChart data={data}>
          <defs>
            <linearGradient id={`grad-${label}`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor={color} stopOpacity={0.3} />
              <stop offset="95%" stopColor={color} stopOpacity={0.05} />
            </linearGradient>
          </defs>
          <XAxis
            dataKey="date"
            tick={{ fill: 'var(--sub)', fontSize: 9 }}
            tickLine={false}
            axisLine={{ stroke: 'var(--border)' }}
          />
          <YAxis
            tick={{ fill: 'var(--sub)', fontSize: 10 }}
            tickLine={false}
            axisLine={false}
            width={40}
          />
          <Tooltip {...tooltipStyle} />
          <Area
            type="monotone"
            dataKey="value"
            stroke={color}
            strokeWidth={2}
            fill={`url(#grad-${label})`}
            connectNulls
            name={label}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export default function WellnessChart({
  dates,
  steps,
  active_cal,
  exercise_min,
  daylight_min,
  mindful_min,
}: WellnessData) {
  return (
    <div
      className="rounded-xl p-4 border"
      style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
    >
      <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
        Wellness &amp; Activity
      </h3>

      {/* Top row: 3 mini bar charts */}
      <div className="flex gap-4 mb-4">
        <MiniBarChart dates={dates} values={steps} label="Steps" color="#00c9ff" />
        <MiniBarChart dates={dates} values={active_cal} label="Active Cal" color="#ff8c42" />
        <MiniBarChart dates={dates} values={exercise_min} label="Exercise Min" color="#22d37a" />
      </div>

      {/* Bottom row: 2 area charts */}
      <div className="flex gap-4">
        <MiniAreaChart dates={dates} values={daylight_min} label="Daylight Min" color="#ffd166" />
        <MiniAreaChart dates={dates} values={mindful_min} label="Mindful Min" color="#9b7fea" />
      </div>
    </div>
  );
}
