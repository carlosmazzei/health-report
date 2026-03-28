import React, { useMemo } from 'react';
import { useDashboard } from '../../context/DashboardContext';
import StackedAreaChart from '../charts/StackedAreaChart';
import TimeSeriesChart from '../charts/TimeSeriesChart';
import { C } from '../../utils/colors';

const SleepPanel: React.FC = () => {
  const { state } = useDashboard();
  const { metrics } = state;

  // ── a) Sleep Stages Stacked Area ──
  const sleepStagesData = useMemo(
    () =>
      metrics
        .filter(
          (r) =>
            r.sleep_deep_min != null ||
            r.sleep_core_min != null ||
            r.sleep_rem_min != null
        )
        .map((r) => ({
          date: r.date,
          sleep_deep_min: r.sleep_deep_min ?? 0,
          sleep_core_min: r.sleep_core_min ?? 0,
          sleep_rem_min: r.sleep_rem_min ?? 0,
        })),
    [metrics]
  );

  // ── b) Sleep Efficiency Trend ──
  const efficiencyData = useMemo(
    () =>
      metrics
        .filter((r) => r.sleep_efficiency != null)
        .map((r) => ({
          date: r.date,
          sleep_efficiency: r.sleep_efficiency,
        })),
    [metrics]
  );

  // ── c) Sleep Duration vs Target ──
  const durationData = useMemo(
    () =>
      metrics
        .filter((r) => r.sleep_total_min != null)
        .map((r) => ({
          date: r.date,
          sleep_hours: Number(((r.sleep_total_min as number) / 60).toFixed(2)),
        })),
    [metrics]
  );

  return (
    <div className="space-y-6">
      {/* Sleep Stages — full width */}
      <StackedAreaChart
        data={sleepStagesData}
        areas={[
          { key: 'sleep_deep_min', color: C.sleepDeep, name: 'Deep' },
          { key: 'sleep_core_min', color: C.sleepCore, name: 'Core' },
          { key: 'sleep_rem_min', color: C.sleepRem, name: 'REM' },
        ]}
        title="Sleep Stages (minutes)"
      />

      {/* Efficiency + Duration — side by side */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <TimeSeriesChart
          data={efficiencyData}
          lines={[
            {
              key: 'sleep_efficiency',
              color: C.green,
              name: 'Efficiency',
            },
          ]}
          referenceLines={[
            { y: 85, label: '85% (Good)', color: C.green, strokeDasharray: '6 4' },
          ]}
          title="Sleep Efficiency (%)"
        />

        <TimeSeriesChart
          data={durationData}
          lines={[
            {
              key: 'sleep_hours',
              color: C.accent,
              name: 'Sleep Duration',
            },
          ]}
          referenceLines={[
            { y: 8, label: '8h Target', color: C.yellow, strokeDasharray: '6 4' },
          ]}
          title="Sleep Duration (hours)"
        />
      </div>
    </div>
  );
};

export default SleepPanel;
