import React, { useState } from 'react';
import { C } from '../../utils/colors';

interface HeatmapChartProps {
  data: Array<{ row: string; col: string; value: number }>;
  rowLabels: string[];
  colLabels: string[];
  colorScale?: { min: string; max: string };
  height?: number;
  title?: string;
}

/** Parse a hex color to [r, g, b]. */
function hexToRgb(hex: string): [number, number, number] {
  const h = hex.replace('#', '');
  return [
    parseInt(h.substring(0, 2), 16),
    parseInt(h.substring(2, 4), 16),
    parseInt(h.substring(4, 6), 16),
  ];
}

/** Interpolate between two hex colors by t in [0,1]. */
function lerpColor(a: string, b: string, t: number): string {
  const [r1, g1, b1] = hexToRgb(a);
  const [r2, g2, b2] = hexToRgb(b);
  const r = Math.round(r1 + (r2 - r1) * t);
  const g = Math.round(g1 + (g2 - g1) * t);
  const bl = Math.round(b1 + (b2 - b1) * t);
  return `rgb(${r},${g},${bl})`;
}

const HeatmapChart: React.FC<HeatmapChartProps> = ({
  data,
  rowLabels,
  colLabels,
  colorScale,
  height,
  title,
}) => {
  const [tooltip, setTooltip] = useState<{
    row: string;
    col: string;
    value: number;
    x: number;
    y: number;
  } | null>(null);

  const minColor = colorScale?.min ?? C.panel;
  const maxColor = colorScale?.max ?? C.accent;

  // Build lookup and find value range
  const lookup = new Map<string, number>();
  let vMin = Infinity;
  let vMax = -Infinity;
  for (const d of data) {
    const key = `${d.row}__${d.col}`;
    lookup.set(key, d.value);
    if (d.value < vMin) vMin = d.value;
    if (d.value > vMax) vMax = d.value;
  }
  if (vMin === Infinity) {
    vMin = 0;
    vMax = 1;
  }
  const vRange = vMax - vMin || 1;

  const cellSize = 40;
  const labelWidth = 100;
  const computedHeight = height ?? rowLabels.length * cellSize + 60;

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
        position: 'relative',
      }}
    >
      {title && (
        <h3 style={{ color: C.text, margin: '0 0 16px', fontSize: 16, fontWeight: 600 }}>
          {title}
        </h3>
      )}
      <div style={{ overflowX: 'auto' }}>
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: `${labelWidth}px repeat(${colLabels.length}, ${cellSize}px)`,
            gridTemplateRows: `28px repeat(${rowLabels.length}, ${cellSize}px)`,
            gap: 2,
            minHeight: computedHeight,
          }}
        >
          {/* Top-left empty corner */}
          <div />
          {/* Column headers */}
          {colLabels.map((col) => (
            <div
              key={col}
              style={{
                color: C.sub,
                fontSize: 11,
                display: 'flex',
                alignItems: 'flex-end',
                justifyContent: 'center',
                paddingBottom: 4,
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
              }}
            >
              {col}
            </div>
          ))}
          {/* Rows */}
          {rowLabels.map((row) => (
            <React.Fragment key={row}>
              <div
                style={{
                  color: C.sub,
                  fontSize: 12,
                  display: 'flex',
                  alignItems: 'center',
                  paddingRight: 8,
                  justifyContent: 'flex-end',
                  whiteSpace: 'nowrap',
                  overflow: 'hidden',
                  textOverflow: 'ellipsis',
                }}
              >
                {row}
              </div>
              {colLabels.map((col) => {
                const v = lookup.get(`${row}__${col}`);
                const t = v != null ? (v - vMin) / vRange : 0;
                const bg = v != null ? lerpColor(minColor, maxColor, t) : C.panel;
                return (
                  <div
                    key={col}
                    style={{
                      background: bg,
                      borderRadius: 4,
                      cursor: 'default',
                      position: 'relative',
                    }}
                    onMouseEnter={(e) => {
                      if (v != null) {
                        const rect = e.currentTarget.getBoundingClientRect();
                        setTooltip({ row, col, value: v, x: rect.left + rect.width / 2, y: rect.top });
                      }
                    }}
                    onMouseLeave={() => setTooltip(null)}
                  />
                );
              })}
            </React.Fragment>
          ))}
        </div>
      </div>
      {/* Tooltip */}
      {tooltip && (
        <div
          style={{
            position: 'fixed',
            left: tooltip.x,
            top: tooltip.y - 40,
            transform: 'translateX(-50%)',
            background: C.panel,
            border: `1px solid ${C.border}`,
            borderRadius: 8,
            padding: '6px 10px',
            color: C.text,
            fontSize: 12,
            whiteSpace: 'nowrap',
            pointerEvents: 'none',
            zIndex: 1000,
          }}
        >
          <strong>{tooltip.row}</strong> / {tooltip.col}: {tooltip.value}
        </div>
      )}
    </div>
  );
};

export default HeatmapChart;
