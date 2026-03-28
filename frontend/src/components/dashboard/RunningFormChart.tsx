import { useMemo } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  ReferenceArea,
} from 'recharts';
import type { RunningData } from '../../types/metrics';

type Props = Omit<RunningData, 'run_vert_osc_cm'>;

interface MiniChartConfig {
  key: keyof Props;
  label: string;
  unit: string;
  color: string;
  referenceArea?: { y1: number; y2: number; color: string };
}

const CHARTS: MiniChartConfig[] = [
  { key: 'run_power_w', label: 'Running Power', unit: 'W', color: '#ff8c42' },
  {
    key: 'run_cadence_spm',
    label: 'Cadence',
    unit: 'spm',
    color: '#4f9eff',
    referenceArea: { y1: 170, y2: 180, color: '#22d37a' },
  },
  { key: 'run_stride_m', label: 'Stride Length', unit: 'm', color: '#22d37a' },
  { key: 'run_gct_ms', label: 'Ground Contact Time', unit: 'ms', color: '#ff4d6a' },
];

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

export default function RunningFormChart(props: Props) {
  const { dates, run_form_score } = props;

  const latestScore = useMemo(() => {
    for (let i = run_form_score.length - 1; i >= 0; i--) {
      if (run_form_score[i] != null) return run_form_score[i]!;
    }
    return null;
  }, [run_form_score]);

  const scoreColor =
    latestScore == null
      ? 'var(--sub)'
      : latestScore > 70
        ? '#22d37a'
        : latestScore > 50
          ? '#ffd166'
          : '#ff4d6a';

  return (
    <div
      className="rounded-xl p-4 border"
      style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
    >
      <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
        Running Form
      </h3>

      {/* Form Score */}
      <div className="flex items-baseline gap-2 mb-4">
        <span className="text-3xl font-bold" style={{ color: scoreColor }}>
          {latestScore != null ? latestScore.toFixed(0) : '—'}
        </span>
        <span className="text-xs" style={{ color: 'var(--sub)' }}>
          Form Score
        </span>
      </div>

      {/* Mini charts */}
      <div className="space-y-3">
        {CHARTS.map((cfg) => (
          <MiniRunChart key={cfg.key} dates={dates} values={props[cfg.key] as (number | null)[]} config={cfg} />
        ))}
      </div>
    </div>
  );
}

function MiniRunChart({
  dates,
  values,
  config,
}: {
  dates: string[];
  values: (number | null)[];
  config: MiniChartConfig;
}) {
  const data = useMemo(
    () => dates.map((d, i) => ({ date: d, value: values[i] })),
    [dates, values],
  );

  return (
    <div>
      <div className="flex items-center justify-between mb-1">
        <span className="text-xs font-medium" style={{ color: 'var(--text)' }}>
          {config.label}
        </span>
        <span className="text-xs" style={{ color: 'var(--sub)' }}>
          {config.unit}
        </span>
      </div>
      <ResponsiveContainer width="100%" height={200}>
        <LineChart data={data}>
          <XAxis
            dataKey="date"
            tick={{ fill: 'var(--sub)', fontSize: 10 }}
            tickLine={false}
            axisLine={{ stroke: 'var(--border)' }}
          />
          <YAxis
            tick={{ fill: 'var(--sub)', fontSize: 10 }}
            tickLine={false}
            axisLine={false}
            domain={['auto', 'auto']}
            width={45}
          />
          <Tooltip {...tooltipStyle} />
          {config.referenceArea && (
            <ReferenceArea
              y1={config.referenceArea.y1}
              y2={config.referenceArea.y2}
              fill={config.referenceArea.color}
              fillOpacity={0.1}
            />
          )}
          <Line
            type="monotone"
            dataKey="value"
            stroke={config.color}
            strokeWidth={2}
            dot={false}
            connectNulls
            name={config.label}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
