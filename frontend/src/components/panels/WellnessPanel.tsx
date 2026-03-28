import React, { useMemo } from 'react';
import { useDashboard } from '../../context/DashboardContext';
import TimeSeriesChart from '../charts/TimeSeriesChart';
import { C } from '../../utils/colors';

const WellnessPanel: React.FC = () => {
  const { state } = useDashboard();
  const { metrics } = state;

  // ── a) Steps Trend ──
  const stepsData = useMemo(
    () =>
      metrics
        .filter((r) => r.steps != null)
        .map((r) => ({
          date: r.date,
          steps: r.steps,
          steps_7d: r.steps_7d ?? null,
        })),
    [metrics]
  );

  // ── b) Daylight Exposure ──
  const daylightData = useMemo(
    () =>
      metrics
        .filter((r) => r.daylight_min != null)
        .map((r) => ({
          date: r.date,
          daylight_min: r.daylight_min,
        })),
    [metrics]
  );

  // ── c) Mindfulness ──
  const mindfulData = useMemo(
    () =>
      metrics
        .filter((r) => r.mindful_min != null)
        .map((r) => ({
          date: r.date,
          mindful_min: r.mindful_min,
        })),
    [metrics]
  );

  // ── d) Active Calories ──
  const caloriesData = useMemo(
    () =>
      metrics
        .filter((r) => r.active_cal != null)
        .map((r) => ({
          date: r.date,
          active_cal: r.active_cal,
          active_cal_7d: r.active_cal_7d ?? null,
        })),
    [metrics]
  );

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
      {/* a) Steps */}
      <TimeSeriesChart
        data={stepsData}
        lines={[
          { key: 'steps', color: C.accent, name: 'Steps' },
          {
            key: 'steps_7d',
            color: C.accent,
            name: 'Steps (7d)',
            strokeDasharray: '6 4',
          },
        ]}
        referenceLines={[
          { y: 10000, label: '10k Target', color: C.green, strokeDasharray: '6 4' },
        ]}
        title="Daily Steps"
      />

      {/* b) Daylight */}
      <TimeSeriesChart
        data={daylightData}
        lines={[
          { key: 'daylight_min', color: C.yellow, name: 'Daylight (min)' },
        ]}
        title="Daylight Exposure"
      />

      {/* c) Mindfulness */}
      <TimeSeriesChart
        data={mindfulData}
        lines={[
          { key: 'mindful_min', color: C.purple, name: 'Mindful (min)' },
        ]}
        title="Mindfulness Minutes"
      />

      {/* d) Active Calories */}
      <TimeSeriesChart
        data={caloriesData}
        lines={[
          { key: 'active_cal', color: C.orange, name: 'Active Cal' },
          {
            key: 'active_cal_7d',
            color: C.orange,
            name: 'Active Cal (7d)',
            strokeDasharray: '6 4',
          },
        ]}
        title="Active Calories"
      />
    </div>
  );
};

export default WellnessPanel;
