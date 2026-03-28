import { useMemo } from 'react';
import { useDashboard } from '../../context/DashboardContext';
import TimeSeriesChart from '../charts/TimeSeriesChart';
import GaugeChart from '../charts/GaugeChart';
import { C } from '../../utils/colors';

export default function RecoveryPanel() {
  const { state } = useDashboard();
  const metrics = state.metrics ?? [];

  const hrvData = useMemo(
    () => metrics.map((r) => ({ date: r.date, hrv: r.hrv, hrv_7d: r.hrv_7d })),
    [metrics],
  );

  const rhrData = useMemo(
    () => metrics.map((r) => ({ date: r.date, rhr: r.rhr, rhr_7d: r.rhr_7d })),
    [metrics],
  );

  const vo2Data = useMemo(
    () => metrics.map((r) => ({ date: r.date, vo2max: r.vo2max })),
    [metrics],
  );

  const latestRecovery = useMemo(() => {
    for (let i = metrics.length - 1; i >= 0; i--) {
      if (metrics[i].recovery_score != null) return metrics[i].recovery_score as number;
    }
    return null;
  }, [metrics]);

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
      <TimeSeriesChart
        title="HRV Trend"
        data={hrvData}
        lines={[
          { key: 'hrv', color: C.purple, name: 'HRV (ms)' },
          { key: 'hrv_7d', color: C.purple, name: 'HRV 7d', strokeDasharray: '5 5' },
        ]}
      />
      <TimeSeriesChart
        title="Resting Heart Rate"
        data={rhrData}
        lines={[
          { key: 'rhr', color: C.red, name: 'RHR (bpm)' },
          { key: 'rhr_7d', color: C.red, name: 'RHR 7d', strokeDasharray: '5 5' },
        ]}
      />
      <TimeSeriesChart
        title="VO2 Max"
        data={vo2Data}
        lines={[{ key: 'vo2max', color: C.teal, name: 'VO2 Max' }]}
        referenceLines={[
          { y: 38, color: C.red, label: 'Poor' },
          { y: 44, color: C.yellow, label: 'Good' },
          { y: 51, color: C.green, label: 'Excellent' },
        ]}
      />
      <div className="flex items-center justify-center">
        {latestRecovery != null ? (
          <GaugeChart
            title="Recovery Score"
            value={latestRecovery}
            min={0}
            max={100}
            zones={[
              { from: 0, to: 40, color: C.red, label: 'Poor' },
              { from: 40, to: 60, color: C.orange, label: 'Fair' },
              { from: 60, to: 80, color: C.yellow, label: 'Good' },
              { from: 80, to: 100, color: C.green, label: 'Excellent' },
            ]}
          />
        ) : (
          <div className="rounded-xl border border-[#272B42] bg-[#1A1D2E] p-6 flex items-center justify-center w-full h-full">
            <p className="text-[#6B7594] text-sm">No recovery score data available</p>
          </div>
        )}
      </div>
    </div>
  );
}
