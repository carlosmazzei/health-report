import {
  ComposedChart,
  Bar,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';

interface StrengthToMassRatioProps {
  dates: string[];
  e1rm: (number | null)[];
  muscleMass: (number | null)[];
}

export default function StrengthToMassRatio({
  dates,
  e1rm,
  muscleMass,
}: StrengthToMassRatioProps) {
  const chartData = dates.map((date, i) => ({
    date,
    e1rm: e1rm[i],
    muscleMass: muscleMass[i],
  }));

  return (
    <div
      className="rounded-xl p-4 border"
      style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
    >
      <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
        Strength vs. Muscle Mass
      </h3>
      <ResponsiveContainer width="100%" height={280}>
        <ComposedChart data={chartData} margin={{ top: 10, right: 20, bottom: 10, left: 0 }}>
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
          {/* Left Y axis: e1RM */}
          <YAxis
            yAxisId="left"
            tick={{ fill: 'var(--sub)', fontSize: 11 }}
            stroke="var(--border)"
            label={{
              value: 'e1RM (kg)',
              angle: -90,
              position: 'insideLeft',
              fill: '#4f9eff',
              fontSize: 10,
              offset: 10,
            }}
          />
          {/* Right Y axis: muscle mass */}
          <YAxis
            yAxisId="right"
            orientation="right"
            tick={{ fill: 'var(--sub)', fontSize: 11 }}
            stroke="var(--border)"
            domain={['auto', 'auto']}
            label={{
              value: 'Muscle (kg)',
              angle: 90,
              position: 'insideRight',
              fill: '#22d37a',
              fontSize: 10,
              offset: 10,
            }}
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
            formatter={((value: unknown, name: unknown) => {
              if (value == null) return ['—', name];
              const label = name === 'e1rm' ? 'e1RM' : 'Muscle Mass';
              return [`${Number(value).toFixed(1)} kg`, label];
            }) as never}
          />
          <Legend
            wrapperStyle={{ fontSize: 11, color: 'var(--sub)' }}
            formatter={(value: string) =>
              value === 'e1rm' ? 'e1RM (kg)' : 'Muscle Mass (kg)'
            }
          />
          {/* Bars for e1RM */}
          <Bar
            yAxisId="left"
            dataKey="e1rm"
            fill="#4f9eff"
            fillOpacity={0.7}
            radius={[3, 3, 0, 0]}
            barSize={16}
            name="e1rm"
          />
          {/* Line for muscle mass on secondary axis */}
          <Line
            yAxisId="right"
            type="monotone"
            dataKey="muscleMass"
            stroke="#22d37a"
            strokeWidth={2}
            dot={{ fill: '#22d37a', r: 3 }}
            connectNulls
            name="muscleMass"
          />
        </ComposedChart>
      </ResponsiveContainer>
      <p
        className="text-[11px] mt-2 text-center leading-relaxed"
        style={{ color: 'var(--sub)' }}
      >
        Bars show estimated 1-rep max (e1RM) over time. The green line tracks
        muscle mass on the right axis. Rising strength alongside rising muscle
        mass indicates effective progressive overload.
      </p>
    </div>
  );
}
