import React from 'react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import { C } from '../../utils/colors';

interface StackedAreaDef {
  key: string;
  color: string;
  name: string;
}

interface StackedAreaChartProps {
  data: Array<Record<string, any>>;
  xKey?: string;
  areas: StackedAreaDef[];
  height?: number;
  title?: string;
}

const formatDate = (tick: string) => {
  const d = new Date(tick);
  if (isNaN(d.getTime())) return tick;
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
};

const StackedAreaChart: React.FC<StackedAreaChartProps> = ({
  data,
  xKey = 'date',
  areas,
  height = 300,
  title,
}) => {
  if (!data || data.length === 0) {
    return (
      <div
        style={{
          background: C.card,
          borderRadius: 12,
          border: `1px solid ${C.border}`,
          padding: 24,
        }}
      >
        {title && (
          <h3 style={{ color: C.text, margin: '0 0 16px', fontSize: 16, fontWeight: 600 }}>
            {title}
          </h3>
        )}
        <div style={{ color: C.sub, textAlign: 'center', padding: 40 }}>No data available</div>
      </div>
    );
  }

  return (
    <div
      style={{
        background: C.card,
        borderRadius: 12,
        border: `1px solid ${C.border}`,
        padding: 24,
      }}
    >
      {title && (
        <h3 style={{ color: C.text, margin: '0 0 16px', fontSize: 16, fontWeight: 600 }}>
          {title}
        </h3>
      )}
      <ResponsiveContainer width="100%" height={height}>
        <AreaChart data={data} margin={{ top: 8, right: 16, left: 8, bottom: 8 }}>
          <CartesianGrid stroke={C.grid} strokeDasharray="3 3" vertical={false} />
          <XAxis
            dataKey={xKey}
            tickFormatter={formatDate}
            stroke={C.sub}
            tick={{ fill: C.sub, fontSize: 12 }}
            tickLine={false}
            axisLine={{ stroke: C.border }}
          />
          <YAxis
            stroke={C.sub}
            tick={{ fill: C.sub, fontSize: 12 }}
            tickLine={false}
            axisLine={false}
          />
          <Tooltip
            contentStyle={{
              background: C.panel,
              border: `1px solid ${C.border}`,
              borderRadius: 8,
              color: C.text,
              fontSize: 13,
            }}
            labelFormatter={(label: any) => formatDate(String(label))}
          />
          <Legend
            verticalAlign="bottom"
            wrapperStyle={{ color: C.sub, fontSize: 12, paddingTop: 8 }}
          />
          {areas.map((area) => (
            <Area
              key={area.key}
              type="monotone"
              dataKey={area.key}
              name={area.name}
              stackId="1"
              stroke={area.color}
              fill={area.color}
              fillOpacity={0.7}
            />
          ))}
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};

export default StackedAreaChart;
