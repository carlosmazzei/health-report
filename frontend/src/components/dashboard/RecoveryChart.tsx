import {
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Scatter,
  ComposedChart,
} from 'recharts';

interface RecoveryChartProps {
  dates: string[];
  rhr: (number | null)[];
  hrv: (number | null)[];
  vo2max: (number | null)[];
  rhr_7d: (number | null)[];
  hrv_7d: (number | null)[];
  vo2max_7d: (number | null)[];
}

interface DataPoint {
  date: string;
  [key: string]: string | number | null | undefined;
}

function buildData(
  dates: string[],
  raw: (number | null)[],
  avg: (number | null)[],
  rawKey: string,
  avgKey: string,
): DataPoint[] {
  return dates
    .map((d, i) => ({
      date: d,
      [rawKey]: raw[i],
      [avgKey]: avg[i],
    }))
    .filter((p) => p[rawKey] != null || p[avgKey] != null);
}

function MiniRecoveryChart({
  data,
  rawKey,
  avgKey,
  color,
  title,
  unit,
}: {
  data: DataPoint[];
  rawKey: string;
  avgKey: string;
  color: string;
  title: string;
  unit: string;
}) {
  return (
    <div className="mb-2">
      <div className="flex items-center gap-2 mb-1">
        <div
          className="rounded-full"
          style={{ width: 8, height: 8, background: color }}
        />
        <span className="text-xs font-medium" style={{ color: 'var(--sub)' }}>
          {title}
        </span>
      </div>
      <ResponsiveContainer width="100%" height={160}>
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
            tick={{ fontSize: 10, fill: 'var(--sub)' }}
            tickLine={false}
            axisLine={false}
            unit={unit}
            width={50}
            domain={['auto', 'auto']}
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
          <Scatter
            dataKey={rawKey}
            fill={color}
            opacity={0.5}
            r={2.5}
            name={title}
          />
          <Line
            dataKey={avgKey}
            type="monotone"
            stroke={color}
            strokeWidth={2}
            dot={false}
            name={`${title} 7d avg`}
            connectNulls
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}

export default function RecoveryChart({
  dates,
  rhr,
  hrv,
  vo2max,
  rhr_7d,
  hrv_7d,
  vo2max_7d,
}: RecoveryChartProps) {
  const rhrData = buildData(dates, rhr, rhr_7d, 'rhr', 'rhr_7d');
  const hrvData = buildData(dates, hrv, hrv_7d, 'hrv', 'hrv_7d');
  const vo2Data = buildData(dates, vo2max, vo2max_7d, 'vo2max', 'vo2max_7d');

  return (
    <div
      className="rounded-xl p-4 border"
      style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
    >
      <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
        Recovery Metrics
      </h3>
      <MiniRecoveryChart
        data={rhrData}
        rawKey="rhr"
        avgKey="rhr_7d"
        color="#ff4d6a"
        title="Resting Heart Rate"
        unit=" bpm"
      />
      <MiniRecoveryChart
        data={hrvData}
        rawKey="hrv"
        avgKey="hrv_7d"
        color="#22d37a"
        title="Heart Rate Variability"
        unit=" ms"
      />
      <MiniRecoveryChart
        data={vo2Data}
        rawKey="vo2max"
        avgKey="vo2max_7d"
        color="#1fcecb"
        title="VO₂ Max"
        unit=""
      />
    </div>
  );
}
