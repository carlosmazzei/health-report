import React from 'react';
import { PieChart, Pie, Cell, ResponsiveContainer } from 'recharts';
import { C } from '../../utils/colors';

interface GaugeZone {
  from: number;
  to: number;
  color: string;
  label?: string;
}

interface GaugeChartProps {
  value: number;
  min?: number;
  max?: number;
  title?: string;
  unit?: string;
  zones?: GaugeZone[];
  height?: number;
}

const GaugeChart: React.FC<GaugeChartProps> = ({
  value,
  min = 0,
  max = 100,
  title,
  unit = '',
  zones,
  height = 200,
}) => {
  const clampedValue = Math.min(Math.max(value, min), max);
  const range = max - min;
  const fraction = range > 0 ? (clampedValue - min) / range : 0;

  // Determine the fill color based on zones or default
  let fillColor: string = C.accent;
  if (zones && zones.length > 0) {
    for (const zone of zones) {
      if (clampedValue >= zone.from && clampedValue <= zone.to) {
        fillColor = zone.color;
        break;
      }
    }
  }

  // Build pie data: filled portion + empty portion + invisible bottom half
  const filledAngle = fraction * 180;
  const emptyAngle = 180 - filledAngle;

  const pieData = [
    { name: 'value', value: filledAngle, color: fillColor },
    { name: 'empty', value: emptyAngle, color: C.border },
    { name: 'hidden', value: 180, color: 'transparent' },
  ];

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
        <h3 style={{ color: C.text, margin: '0 0 8px', fontSize: 16, fontWeight: 600 }}>
          {title}
        </h3>
      )}
      <div style={{ position: 'relative' }}>
        <ResponsiveContainer width="100%" height={height}>
          <PieChart>
            <Pie
              data={pieData}
              cx="50%"
              cy="70%"
              startAngle={180}
              endAngle={0}
              innerRadius="60%"
              outerRadius="85%"
              dataKey="value"
              stroke="none"
              isAnimationActive={true}
            >
              {pieData.map((entry, idx) => (
                <Cell key={idx} fill={entry.color} />
              ))}
            </Pie>
          </PieChart>
        </ResponsiveContainer>
        {/* Center label */}
        <div
          style={{
            position: 'absolute',
            top: '55%',
            left: '50%',
            transform: 'translate(-50%, -50%)',
            textAlign: 'center',
            pointerEvents: 'none',
          }}
        >
          <div style={{ color: C.text, fontSize: 28, fontWeight: 700, lineHeight: 1 }}>
            {typeof value === 'number' && !isNaN(value) ? value.toFixed(1) : '--'}
          </div>
          {unit && (
            <div style={{ color: C.sub, fontSize: 13, marginTop: 2 }}>{unit}</div>
          )}
        </div>
      </div>
      {/* Zone labels */}
      {zones && zones.length > 0 && (
        <div
          style={{
            display: 'flex',
            justifyContent: 'center',
            gap: 12,
            flexWrap: 'wrap',
            marginTop: 4,
          }}
        >
          {zones.map((zone, i) => (
            <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
              <div
                style={{
                  width: 8,
                  height: 8,
                  borderRadius: '50%',
                  background: zone.color,
                }}
              />
              <span style={{ color: C.sub, fontSize: 11 }}>
                {zone.label ?? `${zone.from}–${zone.to}`}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default GaugeChart;
