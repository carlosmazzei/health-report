import { useApi } from '../hooks/useApi';
import { getSummary, getBodyComp, getRecovery, getSleep, getTrainingLoad, getWorkouts } from '../lib/api';
import KPICards from '../components/dashboard/KPICards';
import RecoveryChart from '../components/dashboard/RecoveryChart';
import SleepChart from '../components/dashboard/SleepChart';
import BodyCompChart from '../components/dashboard/BodyCompChart';
import TrainingLoadChart from '../components/dashboard/TrainingLoadChart';
import WorkoutCalendar from '../components/dashboard/WorkoutCalendar';
import type { Dataset } from '../types/metrics';

interface Props {
  dataset: Dataset;
  start: string;
  end: string;
}

export default function DashboardPage({ dataset, start, end }: Props) {
  const params = { dataset_id: dataset.id, start, end };

  const { data: summary } = useApi(() => getSummary(params), [dataset.id, start, end]);
  const { data: bodyComp } = useApi(() => getBodyComp(params), [dataset.id, start, end]);
  const { data: recovery } = useApi(() => getRecovery(params), [dataset.id, start, end]);
  const { data: sleep } = useApi(() => getSleep(params), [dataset.id, start, end]);
  const { data: training } = useApi(() => getTrainingLoad(params), [dataset.id, start, end]);
  const { data: workouts } = useApi(() => getWorkouts(params), [dataset.id, start, end]);

  // Extract latest values for KPI cards
  const latest = (arr: (number | null)[] | undefined) => {
    if (!arr) return undefined;
    for (let i = arr.length - 1; i >= 0; i--) {
      if (arr[i] != null) return arr[i]!;
    }
    return undefined;
  };

  return (
    <div className="space-y-6">
      {/* KPI Row */}
      <KPICards
        weight={latest(bodyComp?.weight_kg)}
        bodyFat={latest(bodyComp?.body_fat_pct)}
        leanMass={latest(bodyComp?.lean_mass_kg)}
        vo2max={latest(recovery?.vo2max)}
        rhr={latest(recovery?.rhr)}
        hrv={latest(recovery?.hrv)}
        sleepHours={(() => {
          const v = latest(sleep?.sleep_total_min);
          return v != null ? v / 60 : undefined;
        })()}
        steps={latest(undefined)} // daily metrics has steps, but we fetch separately if needed
      />

      {/* Charts grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {recovery && (
          <RecoveryChart
            dates={recovery.dates}
            rhr={recovery.rhr}
            hrv={recovery.hrv}
            vo2max={recovery.vo2max}
            rhr_7d={recovery.rhr_7d}
            hrv_7d={recovery.hrv_7d}
            vo2max_7d={recovery.vo2max_7d}
          />
        )}

        {sleep && (
          <SleepChart
            dates={sleep.dates}
            sleep_rem_min={sleep.sleep_rem_min}
            sleep_core_min={sleep.sleep_core_min}
            sleep_deep_min={sleep.sleep_deep_min}
            sleep_awake_min={sleep.sleep_awake_min}
            sleep_efficiency={sleep.sleep_efficiency}
          />
        )}

        {bodyComp && (
          <BodyCompChart
            dates={bodyComp.dates}
            weight_kg={bodyComp.weight_kg}
            body_fat_pct={bodyComp.body_fat_pct}
            lean_mass_kg={bodyComp.lean_mass_kg}
            weight_kg_7d={bodyComp.weight_kg_7d}
            body_fat_pct_7d={bodyComp.body_fat_pct_7d}
            lean_mass_kg_7d={bodyComp.lean_mass_kg_7d}
          />
        )}

        {training && (
          <TrainingLoadChart
            dates={training.dates}
            workout_load={training.workout_load}
            acwr={training.acwr}
            acwr_acute={training.acwr_acute}
            acwr_chronic={training.acwr_chronic}
          />
        )}
      </div>

      {/* Workout Calendar */}
      {workouts && workouts.length > 0 && (
        <WorkoutCalendar workouts={workouts} />
      )}

      {/* Recommendations */}
      {summary && summary.recommendations.length > 0 && (
        <div className="rounded-xl p-4 border" style={{ background: 'var(--card)', borderColor: 'var(--border)' }}>
          <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
            Recommendations
          </h3>
          <ul className="space-y-2">
            {summary.recommendations.map((r, i) => (
              <li key={i} className="text-sm flex items-start gap-2" style={{ color: 'var(--sub)' }}>
                <span style={{ color: 'var(--accent)' }}>&#9679;</span>
                {r}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
