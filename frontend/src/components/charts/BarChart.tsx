import React from 'react';
import {
  BarChart as RechartsBarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import { C } from '../../utils/colors';

interface BarDef {
  key: string;
  color: string;
  name: string;
  stackId?: string;
}

interface BarChartProps {
  data: Array<Record<string, any>>;
  xKey?: string;
  bars: BarDef[];
  height?: number;
  title?: string;
  layout?: 'horizontal' | 'vertical';
}

const BarChart: React.FC<BarChartProps> = ({
  data,
  xKey = 'name',
  bars,
  height = 300,
  title,
  layout = 'horizontal',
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

  const isVertical = layout === 'vertical';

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
        <RechartsBarChart
          data={data}
          layout={isVertical ? 'vertical' : 'horizontal'}
          margin={{ top: 8, right: 16, left: 8, bottom: 8 }}
        >
          <CartesianGrid stroke={C.grid} strokeDasharray="3 3" vertical={!isVertical} horizontal={isVertical || undefined} />
          {isVertical ? (
            <>
              <XAxis type="number" stroke={C.sub} tick={{ fill: C.sub, fontSize: 12 }} tickLine={false} axisLine={{ stroke: C.border }} />
              <YAxis dataKey={xKey} type="category" stroke={C.sub} tick={{ fill: C.sub, fontSize: 12 }} tickLine={false} axisLine={false} width={100} />
            </>
          ) : (
            <>
              <XAxis dataKey={xKey} stroke={C.sub} tick={{ fill: C.sub, fontSize: 12 }} tickLine={false} axisLine={{ stroke: C.border }} />
              <YAxis stroke={C.sub} tick={{ fill: C.sub, fontSize: 12 }} tickLine={false} axisLine={false} />
            </>
          )}
          <Tooltip
            contentStyle={{
              background: C.panel,
              border: `1px solid ${C.border}`,
              borderRadius: 8,
              color: C.text,
              fontSize: 13,
            }}
          />
          <Legend
            verticalAlign="bottom"
            wrapperStyle={{ color: C.sub, fontSize: 12, paddingTop: 8 }}
          />
          {bars.map((bar) => (
            <Bar
              key={bar.key}
              dataKey={bar.key}
              name={bar.name}
              fill={bar.color}
              stackId={bar.stackId}
              radius={bar.stackId ? undefined : [4, 4, 0, 0]}
              maxBarSize={40}
            />
          ))}
        </RechartsBarChart>
      </ResponsiveContainer>
    </div>
  );
};

export default BarChart;
