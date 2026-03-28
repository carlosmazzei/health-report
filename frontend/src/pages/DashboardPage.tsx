import { useEffect } from 'react';
import { useDashboard } from '../context/DashboardContext';
import { useRefreshData } from '../hooks/useMetrics';
import Sidebar from '../components/layout/Sidebar';
import Header from '../components/layout/Header';
import MetricCard from '../components/layout/MetricCard';
import BodyRecompPanel from '../components/panels/BodyRecompPanel';
import BodyCompositionPanel from '../components/panels/BodyCompositionPanel';
import StrengthPanel from '../components/panels/StrengthPanel';
import RecoveryPanel from '../components/panels/RecoveryPanel';
import SleepPanel from '../components/panels/SleepPanel';
import TrainingLoadPanel from '../components/panels/TrainingLoadPanel';
import RunningFormPanel from '../components/panels/RunningFormPanel';
import WellnessPanel from '../components/panels/WellnessPanel';

function OverviewPanel() {
  const { state } = useDashboard();
  const { summary, insights } = state;

  const cards: { title: string; value: string; delta?: number; unit?: string; color?: string }[] =
    [];

  if (summary?.summaries) {
    const find = (metric: string) =>
      summary.summaries.find((s) => s.metric === metric);

    const weight = find('weight_kg');
    if (weight?.current != null) {
      cards.push({
        title: 'Weight',
        value: weight.current.toFixed(1),
        delta: weight.delta_pct ?? undefined,
        unit: 'kg',
      });
    }

    const bodyFat = find('body_fat_pct');
    if (bodyFat?.current != null) {
      cards.push({
        title: 'Body Fat',
        value: (bodyFat.current * 100).toFixed(1),
        delta: bodyFat.delta_pct ?? undefined,
        unit: '%',
        color: '#FF4D6A',
      });
    }

    const leanMass = find('lean_mass_kg');
    if (leanMass?.current != null) {
      cards.push({
        title: 'Lean Mass',
        value: leanMass.current.toFixed(1),
        delta: leanMass.delta_pct ?? undefined,
        unit: 'kg',
        color: '#22D37A',
      });
    }

    const hrv = find('hrv');
    if (hrv?.current != null) {
      cards.push({
        title: 'HRV',
        value: hrv.current.toFixed(0),
        delta: hrv.delta_pct ?? undefined,
        unit: 'ms',
        color: '#9B7FEA',
      });
    }

    const rhr = find('rhr');
    if (rhr?.current != null) {
      cards.push({
        title: 'Resting HR',
        value: rhr.current.toFixed(0),
        delta: rhr.delta_pct ?? undefined,
        unit: 'bpm',
        color: '#FF4D6A',
      });
    }

    const vo2 = find('vo2max');
    if (vo2?.current != null) {
      cards.push({
        title: 'VO2 Max',
        value: vo2.current.toFixed(1),
        delta: vo2.delta_pct ?? undefined,
        unit: 'ml/kg/min',
        color: '#1FCECB',
      });
    }
  }

  if (insights?.sleep) {
    cards.push({
      title: 'Avg Sleep',
      value: insights.sleep.avg_hours.toFixed(1),
      unit: 'hrs',
      color: '#A78BFA',
    });
    if (insights.sleep.avg_efficiency != null) {
      cards.push({
        title: 'Sleep Efficiency',
        value: insights.sleep.avg_efficiency.toFixed(0),
        unit: '%',
        color: '#A78BFA',
      });
    }
  }

  if (insights?.training) {
    cards.push({
      title: 'Avg ACWR',
      value: insights.training.avg_acwr.toFixed(2),
      color: insights.training.avg_acwr >= 0.8 && insights.training.avg_acwr <= 1.3 ? '#22D37A' : '#F59E0B',
    });
  }

  // Fallback if no data loaded yet
  if (cards.length === 0) {
    return (
      <div className="flex flex-1 items-center justify-center text-[#6B7594]">
        <p>No data available. Adjust your date range or upload new data.</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6">
      <h2 className="text-lg font-semibold text-[#E8EDF8]">Overview</h2>
      <div className="flex flex-wrap gap-4">
        {cards.map((c) => (
          <MetricCard key={c.title} {...c} />
        ))}
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const { state } = useDashboard();
  const refresh = useRefreshData();

  useEffect(() => {
    if (state.hasData && state.metrics.length === 0 && !state.loading) {
      refresh();
    }
  }, [state.hasData, state.metrics.length, state.loading, refresh]);

  const renderPanel = () => {
    switch (state.activeSection) {
      case 'overview':
        return <OverviewPanel />;
      case 'recomp':
        return <BodyRecompPanel />;
      case 'body-composition':
        return <BodyCompositionPanel />;
      case 'strength':
        return <StrengthPanel />;
      case 'recovery':
        return <RecoveryPanel />;
      case 'sleep':
        return <SleepPanel />;
      case 'training-load':
        return <TrainingLoadPanel />;
      case 'running':
        return <RunningFormPanel />;
      case 'wellness':
        return <WellnessPanel />;
      default:
        return <OverviewPanel />;
    }
  };

  return (
    <div className="flex h-screen bg-[#08090F]">
      <Sidebar />
      <div className="flex flex-1 flex-col overflow-hidden">
        <Header />
        <main className="flex-1 overflow-y-auto p-6">
          {state.loading ? (
            <div className="flex h-full items-center justify-center">
              <svg className="h-8 w-8 animate-spin text-[#4F9EFF]" fill="none" viewBox="0 0 24 24">
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                />
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
                />
              </svg>
            </div>
          ) : state.error ? (
            <div className="flex h-full items-center justify-center">
              <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-6 py-4 text-sm text-red-400">
                {state.error}
              </div>
            </div>
          ) : (
            renderPanel()
          )}
        </main>
      </div>
    </div>
  );
}
