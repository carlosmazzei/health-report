import { useMemo } from 'react';

interface VolumeHeatmapDataPoint {
  date: string;
  muscle_groups: string[];
  total_volume_kg: number;
}

interface VolumeHeatmapProps {
  data: VolumeHeatmapDataPoint[];
}

function getISOWeek(dateStr: string): string {
  const date = new Date(dateStr);
  const dayOfWeek = date.getUTCDay() || 7;
  date.setUTCDate(date.getUTCDate() + 4 - dayOfWeek);
  const yearStart = new Date(Date.UTC(date.getUTCFullYear(), 0, 1));
  const weekNum = Math.ceil(
    ((date.getTime() - yearStart.getTime()) / 86400000 + 1) / 7
  );
  return `${date.getUTCFullYear()}-W${String(weekNum).padStart(2, '0')}`;
}

function getWeekLabel(weekKey: string): string {
  // Convert "2024-W05" to a short label
  const parts = weekKey.split('-');
  return parts[1]; // e.g., "W05"
}

export default function VolumeHeatmap({ data }: VolumeHeatmapProps) {
  const { weeks, muscleGroups, volumeMap, rowTotals, colTotals, maxVolume } =
    useMemo(() => {
      // Build volume map: { week -> { muscleGroup -> totalVolume } }
      const vMap: Record<string, Record<string, number>> = {};
      const mgSet = new Set<string>();
      const weekSet = new Set<string>();

      for (const entry of data) {
        const week = getISOWeek(entry.date);
        weekSet.add(week);

        if (!vMap[week]) vMap[week] = {};

        for (const mg of entry.muscle_groups) {
          mgSet.add(mg);
          vMap[week][mg] = (vMap[week][mg] || 0) + entry.total_volume_kg;
        }
      }

      const sortedWeeks = Array.from(weekSet).sort();
      const sortedMg = Array.from(mgSet).sort();

      // Compute totals
      const rTotals: Record<string, number> = {};
      const cTotals: Record<string, number> = {};
      let maxV = 0;

      for (const mg of sortedMg) {
        rTotals[mg] = 0;
        for (const week of sortedWeeks) {
          const val = vMap[week]?.[mg] || 0;
          rTotals[mg] += val;
          cTotals[week] = (cTotals[week] || 0) + val;
          if (val > maxV) maxV = val;
        }
      }

      return {
        weeks: sortedWeeks,
        muscleGroups: sortedMg,
        volumeMap: vMap,
        rowTotals: rTotals,
        colTotals: cTotals,
        maxVolume: maxV,
      };
    }, [data]);

  const getCellColor = (value: number): string => {
    if (value === 0 || maxVolume === 0) return 'var(--panel)';
    const intensity = Math.min(value / maxVolume, 1);
    // Green scale: low intensity = dark green, high = bright green
    const alpha = 0.15 + intensity * 0.85;
    return `rgba(34, 211, 122, ${alpha.toFixed(2)})`;
  };

  const formatVolume = (v: number): string => {
    if (v === 0) return '';
    if (v >= 1000) return `${(v / 1000).toFixed(1)}k`;
    return Math.round(v).toString();
  };

  if (data.length === 0 || muscleGroups.length === 0) {
    return (
      <div
        className="rounded-xl p-4 border"
        style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
      >
        <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
          Volume Heatmap
        </h3>
        <div className="text-xs text-center py-8" style={{ color: 'var(--sub)' }}>
          No volume data available
        </div>
      </div>
    );
  }

  return (
    <div
      className="rounded-xl p-4 border"
      style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
    >
      <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
        Volume Heatmap
      </h3>
      <div style={{ overflowX: 'auto' }}>
        <table
          style={{
            width: '100%',
            borderCollapse: 'separate',
            borderSpacing: '2px',
            fontSize: '10px',
          }}
        >
          <thead>
            <tr>
              <th
                style={{
                  textAlign: 'left',
                  padding: '4px 8px',
                  color: 'var(--sub)',
                  fontWeight: 600,
                  minWidth: 90,
                }}
              >
                Muscle Group
              </th>
              {weeks.map((week) => (
                <th
                  key={week}
                  style={{
                    textAlign: 'center',
                    padding: '4px 4px',
                    color: 'var(--sub)',
                    fontWeight: 500,
                    minWidth: 44,
                  }}
                >
                  {getWeekLabel(week)}
                </th>
              ))}
              <th
                style={{
                  textAlign: 'center',
                  padding: '4px 6px',
                  color: '#22d37a',
                  fontWeight: 600,
                  minWidth: 50,
                }}
              >
                Total
              </th>
            </tr>
          </thead>
          <tbody>
            {muscleGroups.map((mg) => (
              <tr key={mg}>
                <td
                  style={{
                    padding: '4px 8px',
                    color: 'var(--text)',
                    fontWeight: 500,
                    whiteSpace: 'nowrap',
                  }}
                >
                  {mg}
                </td>
                {weeks.map((week) => {
                  const val = volumeMap[week]?.[mg] || 0;
                  return (
                    <td
                      key={week}
                      style={{
                        textAlign: 'center',
                        padding: '4px 2px',
                        borderRadius: 4,
                        background: getCellColor(val),
                        color:
                          val > 0
                            ? val / maxVolume > 0.5
                              ? '#08090f'
                              : '#e8edf8'
                            : 'var(--sub)',
                        fontWeight: val > 0 ? 600 : 400,
                        transition: 'background 0.2s',
                      }}
                      title={`${mg} – ${week}: ${Math.round(val)} kg`}
                    >
                      {formatVolume(val)}
                    </td>
                  );
                })}
                <td
                  style={{
                    textAlign: 'center',
                    padding: '4px 6px',
                    color: 'var(--text)',
                    fontWeight: 700,
                    borderLeft: '2px solid var(--border)',
                  }}
                >
                  {formatVolume(rowTotals[mg])}
                </td>
              </tr>
            ))}
            {/* Column totals row */}
            <tr>
              <td
                style={{
                  padding: '6px 8px',
                  color: '#22d37a',
                  fontWeight: 600,
                  borderTop: '2px solid var(--border)',
                }}
              >
                Total
              </td>
              {weeks.map((week) => (
                <td
                  key={week}
                  style={{
                    textAlign: 'center',
                    padding: '6px 2px',
                    color: 'var(--text)',
                    fontWeight: 700,
                    borderTop: '2px solid var(--border)',
                  }}
                >
                  {formatVolume(colTotals[week] || 0)}
                </td>
              ))}
              <td
                style={{
                  textAlign: 'center',
                  padding: '6px 6px',
                  color: '#22d37a',
                  fontWeight: 700,
                  borderTop: '2px solid var(--border)',
                  borderLeft: '2px solid var(--border)',
                }}
              >
                {formatVolume(
                  Object.values(rowTotals).reduce((a, b) => a + b, 0)
                )}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      {/* Legend */}
      <div
        className="flex items-center justify-end gap-2 mt-3"
        style={{ fontSize: '10px', color: 'var(--sub)' }}
      >
        <span>Low</span>
        <div className="flex gap-0.5">
          {[0.15, 0.3, 0.5, 0.7, 0.85, 1.0].map((intensity, i) => (
            <div
              key={i}
              style={{
                width: 14,
                height: 10,
                borderRadius: 2,
                background: `rgba(34, 211, 122, ${intensity})`,
              }}
            />
          ))}
        </div>
        <span>High</span>
      </div>
    </div>
  );
}
