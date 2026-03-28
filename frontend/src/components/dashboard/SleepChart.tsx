import {
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Line,
  ComposedChart,
  Legend,
} from 'recharts';

interface SleepChartProps {
  dates: string[];
  sleep_rem_min: (number | null)[];
  sleep_core_min: (number | null)[];
  sleep_deep_min: (number | null)[];
  sleep_awake_min: (number | null)[];
  sleep_efficiency: (number | null)[];
}

interface SleepDataPoint {
  date: string;
  deep: number | null;
  core: number | null;
  rem: number | null;
  awake: number | null;
  efficiency: number | null;
}

function toHours(mins: number | null): number | null {
  if (mins == null) return null;
  return Math.round((mins / 60) * 100) / 100;
}

export default function SleepChart({
  dates,
  sleep_rem_min,
  sleep_core_min,
  sleep_deep_min,
  sleep_awake_min,
  sleep_efficiency,
}: SleepChartProps) {
  const data: SleepDataPoint[] = dates
    .map((d, i) => ({
      date: d,
      deep: toHours(sleep_deep_min[i]),
      core: toHours(sleep_core_min[i]),
      rem: toHours(sleep_rem_min[i]),
      awake: toHours(sleep_awake_min[i]),
      efficiency: sleep_efficiency[i],
    }))
    .filter(
      (p) =>
        p.deep != null || p.core != null || p.rem != null || p.awake != null,
    );

  return (
    <div
      className="rounded-xl p-4 border"
      style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
    >
      <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
        Sleep Stages
      </h3>
      <ResponsiveContainer width="100%" height={300}>
        <ComposedChart data={data} margin={{ top: 4, right: 8, bottom: 0, left: -16 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--grid)" />
          <XAxis
            dataKey="date"
            tick={{ fontSize: 10, fill: 'var(--sub)' }}
            tickLine={false}
            axisLine={false}
            minTickGap={40}
          />
          <YAxis
            yAxisId="hours"
            tick={{ fontSize: 10, fill: 'var(--sub)' }}
            tickLine={false}
            axisLine={false}
            unit="h"
            width={50}
          />
          <YAxis
            yAxisId="pct"
            orientation="right"
            tick={{ fontSize: 10, fill: 'var(--sub)' }}
            tickLine={false}
            axisLine={false}
            unit="%"
            domain={[0, 100]}
            width={40}
          />
          <Tooltip
            contentStyle={{
              background: 'var(--card)',
              border: '1px solid var(--border)',
              borderRadius: 8,
              fontSize: 12,
            }}
            labelStyle={{ color: 'var(--sub)' }}
            formatter={((value: unknown, name: unknown) => {
              const v = Number(value);
              if (name === 'Efficiency') return [`${v.toFixed(0)}%`, name];
              return [`${v.toFixed(1)}h`, name];
            }) as never}
          />
          <Legend
            wrapperStyle={{ fontSize: 11, color: 'var(--sub)' }}
            iconSize={8}
          />
          <Bar
            yAxisId="hours"
            dataKey="deep"
            stackId="sleep"
            fill="#1fcecb"
            name="Deep"
            radius={[0, 0, 0, 0]}
          />
          <Bar
            yAxisId="hours"
            dataKey="core"
            stackId="sleep"
            fill="#4f9eff"
            name="Core"
          />
          <Bar
            yAxisId="hours"
            dataKey="rem"
            stackId="sleep"
            fill="#9b7fea"
            name="REM"
          />
          <Bar
            yAxisId="hours"
            dataKey="awake"
            stackId="sleep"
            fill="#ff4d6a"
            name="Awake"
            radius={[2, 2, 0, 0]}
          />
          <Line
            yAxisId="pct"
            dataKey="efficiency"
            type="monotone"
            stroke="#ffd166"
            strokeWidth={2}
            dot={false}
            name="Efficiency"
            connectNulls
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
