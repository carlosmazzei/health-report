import { useMemo } from 'react';
import {
  ComposedChart,
  Bar,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  BarChart,
  Cell,
} from 'recharts';
import type { StrengthData } from '../../types/metrics';

const MUSCLE_COLORS: Record<string, string> = {
  Chest: '#ff4d6a',
  Back: '#4f9eff',
  Shoulders: '#ff8c42',
  Arms: '#9b7fea',
  Quads: '#22d37a',
  Hamstrings: '#ff8c42',
  Glutes: '#1fcecb',
  Calves: '#6b7594',
  Core: '#ffd166',
  Cardio: '#ff6fa8',
  'Full Body': '#00c9ff',
  Other: '#6b7594',
};

function rollingAvg(arr: number[], window: number): (number | null)[] {
  return arr.map((_, i) => {
    if (i < window - 1) return null;
    let sum = 0;
    let count = 0;
    for (let j = i - window + 1; j <= i; j++) {
      if (arr[j] != null) {
        sum += arr[j];
        count++;
      }
    }
    return count > 0 ? sum / count : null;
  });
}

export default function StrengthChart({ daily, volume_by_muscle }: StrengthData) {
  const volumeData = useMemo(() => {
    const e1rmValues = daily.map((d) => d.max_e1rm);
    const rolling = rollingAvg(e1rmValues, 7);
    return daily.map((d, i) => ({
      date: d.date,
      volume: d.total_volume_kg,
      e1rm: d.max_e1rm,
      e1rm_7d: rolling[i],
    }));
  }, [daily]);

  const muscleData = useMemo(() => {
    return Object.entries(volume_by_muscle)
      .sort(([, a], [, b]) => b - a)
      .map(([muscle, vol]) => ({
        muscle,
        volume: Math.round(vol),
        fill: MUSCLE_COLORS[muscle] ?? '#6b7594',
      }));
  }, [volume_by_muscle]);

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

  return (
    <div className="space-y-4">
      {/* Volume + E1RM trend */}
      <div
        className="rounded-xl p-4 border"
        style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
      >
        <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
          Training Volume &amp; Estimated 1RM
        </h3>
        <ResponsiveContainer width="100%" height={300}>
          <ComposedChart data={volumeData}>
            <XAxis
              dataKey="date"
              tick={{ fill: 'var(--sub)', fontSize: 11 }}
              tickLine={false}
              axisLine={{ stroke: 'var(--border)' }}
            />
            <YAxis
              yAxisId="left"
              tick={{ fill: 'var(--sub)', fontSize: 11 }}
              tickLine={false}
              axisLine={false}
              label={{
                value: 'Volume (kg)',
                angle: -90,
                position: 'insideLeft',
                style: { fill: 'var(--sub)', fontSize: 11 },
              }}
            />
            <YAxis
              yAxisId="right"
              orientation="right"
              tick={{ fill: 'var(--sub)', fontSize: 11 }}
              tickLine={false}
              axisLine={false}
              label={{
                value: 'E1RM (kg)',
                angle: 90,
                position: 'insideRight',
                style: { fill: 'var(--sub)', fontSize: 11 },
              }}
            />
            <Tooltip {...tooltipStyle} />
            <Bar
              yAxisId="left"
              dataKey="volume"
              fill="#4f9eff"
              radius={[3, 3, 0, 0]}
              opacity={0.7}
              name="Volume (kg)"
            />
            <Line
              yAxisId="right"
              type="monotone"
              dataKey="e1rm_7d"
              stroke="#22d37a"
              strokeWidth={2}
              dot={false}
              connectNulls
              name="E1RM 7d avg"
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      {/* Volume by muscle group */}
      <div
        className="rounded-xl p-4 border"
        style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
      >
        <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
          Volume by Muscle Group
        </h3>
        <ResponsiveContainer width="100%" height={Math.max(200, muscleData.length * 32)}>
          <BarChart data={muscleData} layout="vertical" margin={{ left: 80 }}>
            <XAxis
              type="number"
              tick={{ fill: 'var(--sub)', fontSize: 11 }}
              tickLine={false}
              axisLine={{ stroke: 'var(--border)' }}
            />
            <YAxis
              dataKey="muscle"
              type="category"
              tick={{ fill: 'var(--sub)', fontSize: 12 }}
              tickLine={false}
              axisLine={false}
              width={75}
            />
            <Tooltip {...tooltipStyle} />
            <Bar dataKey="volume" radius={[0, 4, 4, 0]} name="Volume (kg)">
              {muscleData.map((entry, idx) => (
                <Cell key={idx} fill={entry.fill} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
