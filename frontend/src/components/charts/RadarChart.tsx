import React from 'react';
import {
  Radar,
  RadarChart as RechartsRadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  ResponsiveContainer,
  Tooltip,
} from 'recharts';
import { C } from '../../utils/colors';

interface RadarChartProps {
  data: Array<{ subject: string; value: number; fullMark?: number }>;
  color?: string;
  height?: number;
  title?: string;
}

const RadarChart: React.FC<RadarChartProps> = ({
  data,
  color = C.accent,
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
        <RechartsRadarChart data={data} cx="50%" cy="50%" outerRadius="75%">
          <PolarGrid stroke={C.grid} />
          <PolarAngleAxis
            dataKey="subject"
            tick={{ fill: C.sub, fontSize: 12 }}
          />
          <PolarRadiusAxis
            angle={90}
            tick={{ fill: C.sub, fontSize: 10 }}
            stroke={C.grid}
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
          />
          <Radar
            name="Value"
            dataKey="value"
            stroke={color}
            fill={color}
            fillOpacity={0.25}
            strokeWidth={2}
          />
        </RechartsRadarChart>
      </ResponsiveContainer>
    </div>
  );
};

export default RadarChart;
