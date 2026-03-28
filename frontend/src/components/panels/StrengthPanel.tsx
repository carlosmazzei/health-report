import React, { useMemo } from 'react';
import { useDashboard } from '../../context/DashboardContext';
import TimeSeriesChart from '../charts/TimeSeriesChart';
import StackedAreaChart from '../charts/StackedAreaChart';
import RadarChart from '../charts/RadarChart';
import HeatmapChart from '../charts/HeatmapChart';
import { C, MUSCLE_GROUP_COLORS } from '../../utils/colors';
import { fmtNum, fmtPct } from '../../utils/formatters';

const TOP_EXERCISE_COLORS = [C.accent, C.green, C.orange, C.purple];

const StrengthPanel: React.FC = () => {
  const { state } = useDashboard();
  const { strength, strengthProgression } = state;

  // ── a) e1RM Progression: top 4 exercises by max e1rm ──
  const { e1rmData, e1rmLines } = useMemo(() => {
    // Find top 4 exercises
    const maxByExercise = new Map<string, number>();
    for (const r of strength) {
      if (r.exercise && r.e1rm != null) {
        const cur = maxByExercise.get(r.exercise) ?? 0;
        if (r.e1rm > cur) maxByExercise.set(r.exercise, r.e1rm);
      }
    }
    const topExercises = Array.from(maxByExercise.entries())
      .sort((a, b) => b[1] - a[1])
      .slice(0, 4)
      .map(([name]) => name);

    // Group by date, pivot exercises into columns
    const byDate = new Map<string, Record<string, any>>();
    for (const r of strength) {
      if (!r.exercise || r.e1rm == null || !topExercises.includes(r.exercise)) continue;
      if (!byDate.has(r.date)) byDate.set(r.date, { date: r.date });
      const row = byDate.get(r.date)!;
      const existing = row[r.exercise] as number | undefined;
      if (existing == null || r.e1rm > existing) {
        row[r.exercise] = r.e1rm;
      }
    }
    const data = Array.from(byDate.values()).sort((a, b) =>
      (a.date as string).localeCompare(b.date as string)
    );
    const lines = topExercises.map((ex, i) => ({
      key: ex,
      color: TOP_EXERCISE_COLORS[i],
      name: ex,
    }));

    return { e1rmData: data, e1rmLines: lines };
  }, [strength]);

  // ── b) Volume by Muscle Group (Weekly) ──
  const { weeklyVolumeData, volumeAreas } = useMemo(() => {
    const weekMap = new Map<string, Map<string, number>>();
    const allGroups = new Set<string>();

    for (const r of strength) {
      if (!r.muscle_group || r.volume_kg == null) continue;
      const d = new Date(r.date + 'T00:00:00');
      const monday = new Date(d);
      monday.setDate(d.getDate() - ((d.getDay() + 6) % 7));
      const weekKey = monday.toISOString().split('T')[0];

      allGroups.add(r.muscle_group);
      if (!weekMap.has(weekKey)) weekMap.set(weekKey, new Map());
      const wk = weekMap.get(weekKey)!;
      wk.set(r.muscle_group, (wk.get(r.muscle_group) ?? 0) + r.volume_kg);
    }

    const sortedGroups = Array.from(allGroups).sort();
    const data = Array.from(weekMap.entries())
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([week, groups]) => {
        const row: Record<string, any> = { date: week };
        for (const g of sortedGroups) {
          row[g] = groups.get(g) ?? 0;
        }
        return row;
      });

    const areas = sortedGroups.map((g) => ({
      key: g,
      color: MUSCLE_GROUP_COLORS[g] ?? C.sub,
      name: g,
    }));

    return { weeklyVolumeData: data, volumeAreas: areas };
  }, [strength]);

  // ── c) Muscle Group Balance Radar ──
  const radarData = useMemo(() => {
    const totals = new Map<string, number>();
    for (const r of strength) {
      if (!r.muscle_group || r.volume_kg == null) continue;
      totals.set(r.muscle_group, (totals.get(r.muscle_group) ?? 0) + r.volume_kg);
    }
    const maxVal = Math.max(...totals.values(), 1);
    return Array.from(totals.entries())
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([group, vol]) => ({
        subject: group,
        value: vol,
        fullMark: maxVal,
      }));
  }, [strength]);

  // ── d) Progressive Overload Tracker ──
  const latestProgression = useMemo(() => {
    if (strengthProgression.length === 0) return [];
    // Get the latest week for each muscle group
    const latest = new Map<string, (typeof strengthProgression)[0]>();
    for (const p of strengthProgression) {
      const existing = latest.get(p.muscle_group);
      if (!existing || p.week > existing.week) {
        latest.set(p.muscle_group, p);
      }
    }
    return Array.from(latest.values()).sort((a, b) =>
      a.muscle_group.localeCompare(b.muscle_group)
    );
  }, [strengthProgression]);

  // ── e) Training Frequency Heatmap ──
  const { heatmapData, heatmapRows, heatmapCols } = useMemo(() => {
    const weekSessions = new Map<string, Map<string, Set<string>>>();
    const allGroups = new Set<string>();
    const allWeeks = new Set<string>();

    for (const r of strength) {
      if (!r.muscle_group) continue;
      const d = new Date(r.date + 'T00:00:00');
      const monday = new Date(d);
      monday.setDate(d.getDate() - ((d.getDay() + 6) % 7));
      const weekKey = monday.toISOString().split('T')[0];

      allGroups.add(r.muscle_group);
      allWeeks.add(weekKey);

      if (!weekSessions.has(r.muscle_group)) weekSessions.set(r.muscle_group, new Map());
      const gMap = weekSessions.get(r.muscle_group)!;
      if (!gMap.has(weekKey)) gMap.set(weekKey, new Set());
      gMap.get(weekKey)!.add(r.date);
    }

    const sortedGroups = Array.from(allGroups).sort();
    const sortedWeeks = Array.from(allWeeks).sort();
    const data: { row: string; col: string; value: number }[] = [];

    for (const group of sortedGroups) {
      for (const week of sortedWeeks) {
        const sessions = weekSessions.get(group)?.get(week)?.size ?? 0;
        data.push({ row: group, col: week, value: sessions });
      }
    }

    // Abbreviate week labels
    const colLabels = sortedWeeks.map((w) => {
      const d = new Date(w + 'T00:00:00');
      return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
    });

    return { heatmapData: data, heatmapRows: sortedGroups, heatmapCols: colLabels };
  }, [strength]);

  return (
    <div className="space-y-6">
      {/* e1RM Progression — full width */}
      <TimeSeriesChart
        data={e1rmData}
        lines={e1rmLines}
        title="e1RM Progression (Top 4 Exercises)"
      />

      {/* Volume by Muscle Group — full width */}
      <StackedAreaChart
        data={weeklyVolumeData}
        areas={volumeAreas}
        title="Weekly Volume by Muscle Group (kg)"
      />

      {/* Radar + Progressive Overload — side by side */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <RadarChart
          data={radarData}
          color={C.accent}
          title="Muscle Group Balance"
        />

        {/* Progressive Overload Tracker */}
        <div
          style={{
            background: C.card,
            borderRadius: 12,
            border: `1px solid ${C.border}`,
            padding: 24,
          }}
        >
          <h3
            style={{
              color: C.text,
              margin: '0 0 16px',
              fontSize: 16,
              fontWeight: 600,
            }}
          >
            Progressive Overload
          </h3>
          {latestProgression.length === 0 ? (
            <div style={{ color: C.sub, textAlign: 'center', padding: 40 }}>
              No data available
            </div>
          ) : (
            <div className="space-y-3">
              {latestProgression.map((p) => {
                const pct = p.change_pct;
                let badgeColor: string;
                let badgeBg: string;
                if (pct == null) {
                  badgeColor = C.sub;
                  badgeBg = C.panel;
                } else if (pct > 1) {
                  badgeColor = C.green;
                  badgeBg = 'rgba(34,211,122,0.15)';
                } else if (pct < -1) {
                  badgeColor = C.red;
                  badgeBg = 'rgba(255,77,106,0.15)';
                } else {
                  badgeColor = C.yellow;
                  badgeBg = 'rgba(255,209,102,0.15)';
                }

                return (
                  <div
                    key={p.muscle_group}
                    className="flex items-center justify-between"
                    style={{
                      background: C.panel,
                      borderRadius: 8,
                      padding: '10px 14px',
                    }}
                  >
                    <span style={{ color: C.text, fontSize: 14 }}>
                      {p.muscle_group}
                    </span>
                    <div className="flex items-center gap-3">
                      <span style={{ color: C.sub, fontSize: 13 }}>
                        {fmtNum(p.volume, 0)} kg
                      </span>
                      <span
                        style={{
                          color: badgeColor,
                          background: badgeBg,
                          borderRadius: 6,
                          padding: '2px 8px',
                          fontSize: 13,
                          fontWeight: 600,
                        }}
                      >
                        {pct != null ? fmtPct(pct, 1) : '--'}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Training Frequency Heatmap — full width */}
      <HeatmapChart
        data={heatmapData}
        rowLabels={heatmapRows}
        colLabels={heatmapCols}
        title="Training Frequency (Sessions per Week)"
      />
    </div>
  );
};

export default StrengthPanel;
