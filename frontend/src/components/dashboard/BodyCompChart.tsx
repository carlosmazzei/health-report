import {
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Line,
  Scatter,
  ComposedChart,
} from 'recharts';

interface BodyCompChartProps {
  dates: string[];
  weight_kg: (number | null)[];
  body_fat_pct: (number | null)[];
  lean_mass_kg: (number | null)[];
  weight_kg_7d: (number | null)[];
  body_fat_pct_7d: (number | null)[];
  lean_mass_kg_7d: (number | null)[];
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

function BodyPanel({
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

export default function BodyCompChart({
  dates,
  weight_kg,
  body_fat_pct,
  lean_mass_kg,
  weight_kg_7d,
  body_fat_pct_7d,
  lean_mass_kg_7d,
}: BodyCompChartProps) {
  const weightData = buildData(dates, weight_kg, weight_kg_7d, 'weight', 'weight_7d');
  const bfData = buildData(dates, body_fat_pct, body_fat_pct_7d, 'bodyFat', 'bodyFat_7d');
  const lmData = buildData(dates, lean_mass_kg, lean_mass_kg_7d, 'leanMass', 'leanMass_7d');

  return (
    <div
      className="rounded-xl p-4 border"
      style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
    >
      <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
        Body Composition
      </h3>
      <BodyPanel
        data={weightData}
        rawKey="weight"
        avgKey="weight_7d"
        color="#4f9eff"
        title="Weight"
        unit=" kg"
      />
      <BodyPanel
        data={bfData}
        rawKey="bodyFat"
        avgKey="bodyFat_7d"
        color="#ff4d6a"
        title="Body Fat"
        unit="%"
      />
      <BodyPanel
        data={lmData}
        rawKey="leanMass"
        avgKey="leanMass_7d"
        color="#22d37a"
        title="Lean Mass"
        unit=" kg"
      />
    </div>
  );
}
