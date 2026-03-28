import React, { useMemo } from 'react';
import { useDashboard } from '../../context/DashboardContext';
import TimeSeriesChart from '../charts/TimeSeriesChart';
import { C } from '../../utils/colors';

const RunningFormPanel: React.FC = () => {
  const { state } = useDashboard();
  const { metrics } = state;

  // ── a) Form Score Trend ──
  const formScoreData = useMemo(
    () =>
      metrics
        .filter((r) => r.run_form_score != null)
        .map((r) => ({
          date: r.date,
          run_form_score: r.run_form_score,
          run_form_score_7d: r.run_form_score_7d ?? null,
        })),
    [metrics]
  );

  // ── b) Cadence ──
  const cadenceData = useMemo(
    () =>
      metrics
        .filter((r) => r.run_cadence_spm != null)
        .map((r) => ({
          date: r.date,
          run_cadence_spm: r.run_cadence_spm,
        })),
    [metrics]
  );

  // ── c) Ground Contact Time ──
  const gctData = useMemo(
    () =>
      metrics
        .filter((r) => r.run_gct_ms != null)
        .map((r) => ({
          date: r.date,
          run_gct_ms: r.run_gct_ms,
        })),
    [metrics]
  );

  // ── d) Vertical Oscillation ──
  const vertOscData = useMemo(
    () =>
      metrics
        .filter((r) => r.run_vert_osc_cm != null)
        .map((r) => ({
          date: r.date,
          run_vert_osc_cm: r.run_vert_osc_cm,
        })),
    [metrics]
  );

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
      {/* a) Form Score */}
      <TimeSeriesChart
        data={formScoreData}
        lines={[
          { key: 'run_form_score', color: C.accent, name: 'Form Score' },
          {
            key: 'run_form_score_7d',
            color: C.accent,
            name: 'Form Score (7d)',
            strokeDasharray: '6 4',
          },
        ]}
        title="Running Form Score"
      />

      {/* b) Cadence */}
      <TimeSeriesChart
        data={cadenceData}
        lines={[
          { key: 'run_cadence_spm', color: C.accent, name: 'Cadence (spm)' },
        ]}
        referenceLines={[
          { y: 170, label: '170 spm', color: C.yellow, strokeDasharray: '6 4' },
          { y: 180, label: '180 spm', color: C.green, strokeDasharray: '6 4' },
        ]}
        title="Cadence"
      />

      {/* c) Ground Contact Time */}
      <TimeSeriesChart
        data={gctData}
        lines={[
          { key: 'run_gct_ms', color: C.purple, name: 'GCT (ms)' },
        ]}
        referenceLines={[
          { y: 240, label: '240ms (Elite)', color: C.green, strokeDasharray: '6 4' },
        ]}
        title="Ground Contact Time"
      />

      {/* d) Vertical Oscillation */}
      <TimeSeriesChart
        data={vertOscData}
        lines={[
          { key: 'run_vert_osc_cm', color: C.orange, name: 'Vert. Osc. (cm)' },
        ]}
        referenceLines={[
          { y: 6, label: '6cm (Elite)', color: C.green, strokeDasharray: '6 4' },
        ]}
        title="Vertical Oscillation"
      />
    </div>
  );
};

export default RunningFormPanel;
