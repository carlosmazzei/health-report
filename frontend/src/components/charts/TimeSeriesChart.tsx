import React from 'react';
import {
  ComposedChart,
  Line,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ReferenceLine,
  ResponsiveContainer,
} from 'recharts';
import { C } from '../../utils/colors';

interface TimeSeriesLine {
  key: string;
  color: string;
  name: string;
  yAxisId?: 'left' | 'right';
  type?: 'monotone' | 'linear' | 'step';
  strokeDasharray?: string;
  dot?: boolean;
}

interface TimeSeriesArea {
  key: string;
  color: string;
  name: string;
  opacity?: number;
}

interface TimeSeriesReferenceLine {
  y: number;
  label: string;
  color: string;
  strokeDasharray?: string;
}

interface TimeSeriesChartProps {
  data: Array<Record<string, any>>;
  xKey?: string;
  lines: TimeSeriesLine[];
  areas?: TimeSeriesArea[];
  height?: number;
  title?: string;
  referenceLines?: TimeSeriesReferenceLine[];
  showRightAxis?: boolean;
  rightAxisLabel?: string;
  leftAxisLabel?: string;
  formatTooltip?: (value: number, name: string) => string;
}

const formatDate = (tick: string) => {
  const d = new Date(tick);
  if (isNaN(d.getTime())) return tick;
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
};

const TimeSeriesChart: React.FC<TimeSeriesChartProps> = ({
  data,
  xKey = 'date',
  lines,
  areas = [],
  height = 300,
  title,
  referenceLines = [],
  showRightAxis = false,
  rightAxisLabel,
  leftAxisLabel,
  formatTooltip,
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
        <ComposedChart data={data} margin={{ top: 8, right: 16, left: 8, bottom: 8 }}>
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
            yAxisId="left"
            stroke={C.sub}
            tick={{ fill: C.sub, fontSize: 12 }}
            tickLine={false}
            axisLine={false}
            label={
              leftAxisLabel
                ? { value: leftAxisLabel, angle: -90, position: 'insideLeft', fill: C.sub, fontSize: 12 }
                : undefined
            }
          />
          {showRightAxis && (
            <YAxis
              yAxisId="right"
              orientation="right"
              stroke={C.sub}
              tick={{ fill: C.sub, fontSize: 12 }}
              tickLine={false}
              axisLine={false}
              label={
                rightAxisLabel
                  ? { value: rightAxisLabel, angle: 90, position: 'insideRight', fill: C.sub, fontSize: 12 }
                  : undefined
              }
            />
          )}
          <Tooltip
            contentStyle={{
              background: C.panel,
              border: `1px solid ${C.border}`,
              borderRadius: 8,
              color: C.text,
              fontSize: 13,
            }}
            labelFormatter={(label: any) => formatDate(String(label))}
            formatter={(value: any, name: any) =>
              formatTooltip ? [formatTooltip(Number(value), String(name)), name] : [value, name]
            }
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
              fill={area.color}
              stroke={area.color}
              fillOpacity={area.opacity ?? 0.2}
              strokeWidth={0}
              yAxisId="left"
            />
          ))}
          {lines.map((line) => (
            <Line
              key={line.key}
              type={line.type ?? 'monotone'}
              dataKey={line.key}
              name={line.name}
              stroke={line.color}
              strokeWidth={2}
              strokeDasharray={line.strokeDasharray}
              dot={line.dot ?? false}
              yAxisId={line.yAxisId ?? 'left'}
              connectNulls
            />
          ))}
          {referenceLines.map((ref, i) => (
            <ReferenceLine
              key={i}
              y={ref.y}
              yAxisId="left"
              stroke={ref.color}
              strokeDasharray={ref.strokeDasharray ?? '6 4'}
              label={{
                value: ref.label,
                position: 'right',
                fill: ref.color,
                fontSize: 11,
              }}
            />
          ))}
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
};

export default TimeSeriesChart;
