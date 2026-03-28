import { useMemo } from 'react';
import type { CorrelationsData } from '../../types/metrics';

function corrColor(value: number | null): string {
  if (value == null) return 'transparent';
  // negative → red, zero → dark, positive → green
  if (value > 0) {
    const intensity = Math.min(value, 1);
    const r = Math.round(34 + (34 - 34) * intensity);
    const g = Math.round(41 + (211 - 41) * intensity);
    const b = Math.round(55 + (122 - 55) * intensity);
    return `rgba(${r}, ${g}, ${b}, ${0.15 + intensity * 0.7})`;
  } else {
    const intensity = Math.min(Math.abs(value), 1);
    const r = Math.round(34 + (255 - 34) * intensity);
    const g = Math.round(41 + (77 - 41) * intensity);
    const b = Math.round(55 + (106 - 55) * intensity);
    return `rgba(${r}, ${g}, ${b}, ${0.15 + intensity * 0.7})`;
  }
}

function corrTextColor(value: number | null): string {
  if (value == null) return 'var(--sub)';
  const abs = Math.abs(value);
  return abs > 0.5 ? '#fff' : 'var(--sub)';
}

export default function CorrelationHeatmap({ labels, matrix, significant }: CorrelationsData) {
  const size = labels.length;

  const cellSize = useMemo(() => {
    if (size <= 6) return 48;
    if (size <= 10) return 38;
    return 30;
  }, [size]);

  return (
    <div
      className="rounded-xl p-4 border"
      style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
    >
      <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
        Metric Correlations
      </h3>

      {/* Heatmap grid */}
      <div className="overflow-x-auto">
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: `80px repeat(${size}, ${cellSize}px)`,
            gridTemplateRows: `24px repeat(${size}, ${cellSize}px)`,
            gap: 1,
            width: 'fit-content',
          }}
        >
          {/* Top-left empty corner */}
          <div />

          {/* Column headers */}
          {labels.map((label, i) => (
            <div
              key={`col-${i}`}
              className="flex items-end justify-center overflow-hidden"
              style={{
                fontSize: 9,
                color: 'var(--sub)',
                whiteSpace: 'nowrap',
                transform: 'rotate(-45deg)',
                transformOrigin: 'bottom left',
                height: 24,
              }}
              title={label}
            >
              {label.length > 8 ? label.slice(0, 7) + '…' : label}
            </div>
          ))}

          {/* Rows */}
          {labels.map((rowLabel, ri) => (
            <>
              {/* Row label */}
              <div
                key={`row-${ri}`}
                className="flex items-center text-right pr-2 overflow-hidden"
                style={{
                  fontSize: 10,
                  color: 'var(--sub)',
                  whiteSpace: 'nowrap',
                }}
                title={rowLabel}
              >
                {rowLabel.length > 12 ? rowLabel.slice(0, 11) + '…' : rowLabel}
              </div>

              {/* Cells */}
              {labels.map((_, ci) => {
                const val = matrix[ri]?.[ci] ?? null;
                return (
                  <div
                    key={`cell-${ri}-${ci}`}
                    className="flex items-center justify-center rounded-sm"
                    style={{
                      width: cellSize,
                      height: cellSize,
                      background: corrColor(val),
                      color: corrTextColor(val),
                      fontSize: cellSize > 35 ? 10 : 8,
                      fontWeight: 500,
                      cursor: 'default',
                    }}
                    title={`${rowLabel} × ${labels[ci]}: ${val != null ? val.toFixed(2) : 'n/a'}`}
                  >
                    {val != null ? val.toFixed(2) : ''}
                  </div>
                );
              })}
            </>
          ))}
        </div>
      </div>

      {/* Scale legend */}
      <div className="flex items-center gap-2 mt-3">
        <span className="text-[10px]" style={{ color: 'var(--sub)' }}>-1</span>
        <div
          className="flex-1 h-2 rounded-full"
          style={{
            background: 'linear-gradient(to right, #ff4d6a, #222937, #22d37a)',
          }}
        />
        <span className="text-[10px]" style={{ color: 'var(--sub)' }}>+1</span>
      </div>

      {/* Significant correlations */}
      {significant.length > 0 && (
        <div className="mt-4">
          <h4 className="text-xs font-medium mb-2" style={{ color: 'var(--sub)' }}>
            Significant Correlations
          </h4>
          <div className="flex flex-wrap gap-2">
            {significant.map((s, i) => (
              <span
                key={i}
                className="inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-medium"
                style={{
                  background: s.r > 0 ? 'rgba(34,211,122,0.15)' : 'rgba(255,77,106,0.15)',
                  color: s.r > 0 ? '#22d37a' : '#ff4d6a',
                  border: `1px solid ${s.r > 0 ? 'rgba(34,211,122,0.3)' : 'rgba(255,77,106,0.3)'}`,
                }}
              >
                {s.metric1} × {s.metric2}
                <strong style={{ marginLeft: 4 }}>r={s.r.toFixed(2)}</strong>
                <span style={{ opacity: 0.7 }}>p={s.p_value.toFixed(3)}</span>
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
