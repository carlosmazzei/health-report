import React, { useMemo } from 'react';
import { useDashboard } from '../../context/DashboardContext';
import TimeSeriesChart from '../charts/TimeSeriesChart';
import BarChart from '../charts/BarChart';
import { C } from '../../utils/colors';

const TrainingLoadPanel: React.FC = () => {
  const { state } = useDashboard();
  const { metrics } = state;

  // ── a) ACWR Chart with optimal zone band ──
  const acwrData = useMemo(
    () =>
      metrics
        .filter((r) => r.acwr != null)
        .map((r) => ({
          date: r.date,
          acwr: r.acwr,
          optimal_low: 0.8,
          optimal_high: 1.3,
        })),
    [metrics]
  );

  // ── b) Acute vs Chronic Load ──
  const loadData = useMemo(
    () =>
      metrics
        .filter((r) => r.acwr_acute != null || r.acwr_chronic != null)
        .map((r) => ({
          date: r.date,
          acwr_acute: r.acwr_acute,
          acwr_chronic: r.acwr_chronic,
        })),
    [metrics]
  );

  // ── c) Daily Workload ──
  const workloadData = useMemo(
    () =>
      metrics
        .filter((r) => r.workout_load != null)
        .map((r) => ({
          date: r.date,
          workout_load: r.workout_load,
        })),
    [metrics]
  );

  return (
    <div className="space-y-6">
      {/* ACWR — full width */}
      <TimeSeriesChart
        data={acwrData}
        lines={[
          { key: 'acwr', color: C.orange, name: 'ACWR' },
        ]}
        areas={[
          { key: 'optimal_high', color: C.green, name: 'Optimal Zone', opacity: 0.08 },
        ]}
        referenceLines={[
          { y: 0.8, label: 'Undertraining', color: C.accent, strokeDasharray: '6 4' },
          { y: 1.3, label: 'Overreaching', color: C.red, strokeDasharray: '6 4' },
        ]}
        title="Acute:Chronic Workload Ratio (ACWR)"
      />

      {/* Acute/Chronic + Daily Workload — side by side */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <TimeSeriesChart
          data={loadData}
          lines={[
            { key: 'acwr_acute', color: C.orange, name: '7d Avg (Acute)' },
            { key: 'acwr_chronic', color: C.teal, name: '28d Avg (Chronic)' },
          ]}
          title="Acute vs Chronic Load"
        />

        <BarChart
          data={workloadData}
          xKey="date"
          bars={[
            { key: 'workout_load', color: C.accent, name: 'Workout Load' },
          ]}
          title="Daily Workload"
        />
      </div>
    </div>
  );
};

export default TrainingLoadPanel;
