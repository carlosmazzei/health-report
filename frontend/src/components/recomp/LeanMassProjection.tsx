import {
  ComposedChart,
  Line,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';

interface LeanMassProjectionProps {
  dates: string[];
  leanMass: (number | null)[];
  leanMass7d: (number | null)[];
  projectedLean3m: number | null;
  ratePerMonth: number | null;
}

export default function LeanMassProjection({
  dates,
  leanMass,
  leanMass7d,
  projectedLean3m,
  ratePerMonth,
}: LeanMassProjectionProps) {
  // Build data points for actual data
  const chartData = dates.map((date, i) => ({
    date,
    leanMass: leanMass[i],
    leanMass7d: leanMass7d[i],
  }));

  // Build projection data if available
  if (projectedLean3m != null && chartData.length > 0) {
    // Find last valid 7d average
    let lastAvg: number | null = null;
    let lastDate = '';
    for (let i = chartData.length - 1; i >= 0; i--) {
      if (chartData[i].leanMass7d != null) {
        lastAvg = chartData[i].leanMass7d;
        lastDate = chartData[i].date;
        break;
      }
    }

    if (lastAvg != null && lastDate) {
      const startDate = new Date(lastDate);
      // Add projection start point to connect the lines
      const projectionPoints = [
        {
          date: lastDate,
          leanMass: null as number | null,
          leanMass7d: lastAvg as number | null,
          projection: lastAvg,
        },
      ];

      // Add intermediate projection points at 30-day intervals
      for (let month = 1; month <= 3; month++) {
        const projDate = new Date(startDate);
        projDate.setDate(projDate.getDate() + month * 30);
        const projValue =
          lastAvg + (ratePerMonth ?? 0) * month;
        projectionPoints.push({
          date: projDate.toISOString().split('T')[0],
          leanMass: null,
          leanMass7d: null,
          projection: month === 3 ? projectedLean3m : projValue,
        });
      }

      // Merge projection into chartData
      const merged = [
        ...chartData.map((d) => ({ ...d, projection: null as number | null })),
        ...projectionPoints.slice(1), // skip the start point (already in chartData)
      ];

      // Add projection value to the last actual data point
      const lastIdx = chartData.length - 1;
      if (merged[lastIdx]) {
        merged[lastIdx].projection = lastAvg;
      }

      return (
        <div
          className="rounded-xl p-4 border"
          style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
        >
          <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
            Lean Mass Projection
          </h3>
          <ResponsiveContainer width="100%" height={280}>
            <ComposedChart data={merged} margin={{ top: 10, right: 20, bottom: 10, left: 0 }}>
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
                tickFormatter={(val: number) => `${val.toFixed(1)}`}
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
                  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
                }) as never}
              />
              {/* Actual lean mass scatter dots */}
              <Scatter
                dataKey="leanMass"
                fill="#22d37a"
                fillOpacity={0.5}
                r={3}
                name="Lean Mass"
              />
              {/* 7-day average solid line */}
              <Line
                type="monotone"
                dataKey="leanMass7d"
                stroke="#22d37a"
                strokeWidth={2}
                dot={false}
                connectNulls
                name="7d Avg"
              />
              {/* Projection dashed line */}
              <Line
                type="monotone"
                dataKey="projection"
                stroke="#22d37a"
                strokeWidth={2}
                strokeDasharray="6 4"
                dot={false}
                connectNulls
                name="Projection"
              />
            </ComposedChart>
          </ResponsiveContainer>
          {projectedLean3m != null && ratePerMonth != null && (
            <div
              className="mt-2 text-xs text-center px-3 py-1.5 rounded-lg"
              style={{ background: '#22d37a12', color: '#22d37a' }}
            >
              Projected: <strong>{projectedLean3m.toFixed(1)} kg</strong> in 3 months
              ({ratePerMonth >= 0 ? '+' : ''}{ratePerMonth.toFixed(2)} kg/month)
            </div>
          )}
        </div>
      );
    }
  }

  // Fallback: no projection data
  return (
    <div
      className="rounded-xl p-4 border"
      style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
    >
      <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
        Lean Mass Projection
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
          <YAxis
            tick={{ fill: 'var(--sub)', fontSize: 11 }}
            stroke="var(--border)"
            domain={['auto', 'auto']}
            tickFormatter={(val: number) => `${val.toFixed(1)}`}
          />
          <Tooltip
            contentStyle={{
              background: 'var(--card)',
              border: '1px solid var(--border)',
              borderRadius: 8,
              color: 'var(--text)',
              fontSize: 12,
            }}
          />
          <Scatter
            dataKey="leanMass"
            fill="#22d37a"
            fillOpacity={0.5}
            r={3}
            name="Lean Mass"
          />
          <Line
            type="monotone"
            dataKey="leanMass7d"
            stroke="#22d37a"
            strokeWidth={2}
            dot={false}
            connectNulls
            name="7d Avg"
          />
        </ComposedChart>
      </ResponsiveContainer>
      <div
        className="mt-2 text-xs text-center"
        style={{ color: 'var(--sub)' }}
      >
        Not enough data for projection
      </div>
    </div>
  );
}
