import { useMemo } from 'react';
import { useDashboard } from '../../context/DashboardContext';
import TimeSeriesChart from '../charts/TimeSeriesChart';
import BarChart from '../charts/BarChart';
import RadarChart from '../charts/RadarChart';
import { C } from '../../utils/colors';

export default function BodyCompositionPanel() {
  const { state } = useDashboard();
  const metrics = state.metrics ?? [];

  const weightLeanData = useMemo(
    () =>
      metrics.map((r) => ({
        date: r.date,
        weight_kg: r.weight_kg,
        weight_kg_7d: r.weight_kg_7d,
        lean_mass_kg: r.lean_mass_kg,
        lean_mass_kg_7d: r.lean_mass_kg_7d,
      })),
    [metrics],
  );

  const bodyFatData = useMemo(
    () =>
      metrics.map((r) => ({
        date: r.date,
        body_fat_pct: r.body_fat_pct != null ? (r.body_fat_pct as number) * 100 : null,
      })),
    [metrics],
  );

  const radarData = useMemo(() => {
    for (let i = metrics.length - 1; i >= 0; i--) {
      const r = metrics[i];
      if (r.seg_muscle_l_arm != null) {
        const values = [
          { subject: 'L Arm', value: (r.seg_muscle_l_arm as number) ?? 0 },
          { subject: 'R Arm', value: (r.seg_muscle_r_arm as number) ?? 0 },
          { subject: 'Trunk', value: (r.seg_muscle_trunk as number) ?? 0 },
          { subject: 'L Leg', value: (r.seg_muscle_l_leg as number) ?? 0 },
          { subject: 'R Leg', value: (r.seg_muscle_r_leg as number) ?? 0 },
        ];
        const maxVal = Math.max(...values.map((v) => v.value));
        return values.map((v) => ({ ...v, fullMark: Math.ceil(maxVal * 1.2) }));
      }
    }
    return [];
  }, [metrics]);

  const monthlyLeanDelta = useMemo(() => {
    const byMonth: Record<string, { first: number; last: number }> = {};
    for (const r of metrics) {
      if (r.lean_mass_kg == null) continue;
      const key = (r.date as string).slice(0, 7);
      const val = r.lean_mass_kg as number;
      if (!byMonth[key]) byMonth[key] = { first: val, last: val };
      else byMonth[key].last = val;
    }
    return Object.entries(byMonth)
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([month, { first, last }]) => {
        const delta = last - first;
        return {
          date: month,
          lean_delta_pos: delta > 0 ? delta : 0,
          lean_delta_neg: delta < 0 ? delta : 0,
        };
      });
  }, [metrics]);

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
      <TimeSeriesChart
        title="Weight + Lean Mass"
        data={weightLeanData}
        lines={[
          { key: 'weight_kg', color: '#95A5A6', name: 'Weight (kg)', yAxisId: 'left' },
          { key: 'weight_kg_7d', color: '#95A5A6', name: 'Weight 7d', yAxisId: 'left', strokeDasharray: '5 5' },
          { key: 'lean_mass_kg', color: C.green, name: 'Lean Mass (kg)', yAxisId: 'right' },
          { key: 'lean_mass_kg_7d', color: C.green, name: 'Lean Mass 7d', yAxisId: 'right', strokeDasharray: '5 5' },
        ]}
        showRightAxis
      />
      <TimeSeriesChart
        title="Body Fat %"
        data={bodyFatData}
        lines={[{ key: 'body_fat_pct', color: C.red, name: 'Body Fat %' }]}
        referenceLines={[
          { y: 10, color: C.green, label: '10%' },
          { y: 15, color: C.yellow, label: '15%' },
          { y: 20, color: C.orange, label: '20%' },
        ]}
      />
      {radarData.length > 0 ? (
        <RadarChart title="Segmental Muscle" data={radarData} color={C.green} />
      ) : (
        <div className="rounded-xl border border-[#272B42] bg-[#1A1D2E] p-6 flex items-center justify-center">
          <p className="text-[#6B7594] text-sm">No segmental muscle data</p>
        </div>
      )}
      <BarChart
        title="Monthly Lean Mass Change (kg)"
        data={monthlyLeanDelta}
        bars={[
          { key: 'lean_delta_pos', color: C.green, name: 'Gained' },
          { key: 'lean_delta_neg', color: C.red, name: 'Lost' },
        ]}
      />
    </div>
  );
}
