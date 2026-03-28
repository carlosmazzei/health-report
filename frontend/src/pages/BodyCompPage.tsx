import { useApi } from '../hooks/useApi';
import { getBodyComp, getRecomp } from '../lib/api';
import BodyCompChart from '../components/dashboard/BodyCompChart';
import RecompTracker from '../components/recomp/RecompTracker';
import LeanMassProjection from '../components/recomp/LeanMassProjection';
import BodyFatTimeline from '../components/recomp/BodyFatTimeline';
import MuscleGrowthRadar from '../components/recomp/MuscleGrowthRadar';
import type { Dataset } from '../types/metrics';

interface Props {
  dataset: Dataset;
  start: string;
  end: string;
}

export default function BodyCompPage({ dataset, start, end }: Props) {
  const params = { dataset_id: dataset.id, start, end };
  const { data: bodyComp } = useApi(() => getBodyComp(params), [dataset.id, start, end]);
  const { data: recomp } = useApi(() => getRecomp(params), [dataset.id, start, end]);

  if (!bodyComp) {
    return <div className="text-center py-12 text-sm" style={{ color: 'var(--sub)' }}>Loading body composition data...</div>;
  }

  // Extract first and last segmental values for radar
  const firstIdx = (arr: (number | null)[]) => arr.findIndex((v) => v != null);
  const lastIdx = (arr: (number | null)[]) => {
    for (let i = arr.length - 1; i >= 0; i--) if (arr[i] != null) return i;
    return -1;
  };
  const segFields = ['seg_muscle_l_arm', 'seg_muscle_r_arm', 'seg_muscle_trunk', 'seg_muscle_l_leg', 'seg_muscle_r_leg'] as const;
  const radarKeys = ['leftArm', 'rightArm', 'trunk', 'leftLeg', 'rightLeg'] as const;

  const hasSegmental = segFields.some((f) => bodyComp[f].some((v) => v != null));

  const buildRadar = (idx: (arr: (number | null)[]) => number) => {
    const result: Record<string, number | null> = {};
    segFields.forEach((f, i) => {
      const j = idx(bodyComp[f]);
      result[radarKeys[i]] = j >= 0 ? bodyComp[f][j] : null;
    });
    return result as any;
  };

  // Lean mass trend
  const lm = bodyComp.lean_mass_kg.filter((v): v is number => v != null);
  const lmRate = lm.length > 14 ? ((lm[lm.length - 1] - lm[0]) / lm.length) * 30 : null;

  return (
    <div className="space-y-6">
      {recomp && (
        <RecompTracker
          score={recomp.score}
          isRecomposition={recomp.is_recomposition}
          leanMassDelta={recomp.lean_mass_delta_kg}
          bodyFatDelta={recomp.body_fat_delta_pct}
          weightDelta={recomp.weight_delta_kg}
          leanMassRatio={recomp.lean_mass_ratio}
        />
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <BodyCompChart
          dates={bodyComp.dates}
          weight_kg={bodyComp.weight_kg}
          body_fat_pct={bodyComp.body_fat_pct}
          lean_mass_kg={bodyComp.lean_mass_kg}
          weight_kg_7d={bodyComp.weight_kg_7d}
          body_fat_pct_7d={bodyComp.body_fat_pct_7d}
          lean_mass_kg_7d={bodyComp.lean_mass_kg_7d}
        />

        <LeanMassProjection
          dates={bodyComp.dates}
          leanMass={bodyComp.lean_mass_kg}
          leanMass7d={bodyComp.lean_mass_kg_7d}
          projectedLean3m={recomp?.projected_lean_3m_kg ?? null}
          ratePerMonth={lmRate}
        />

        <BodyFatTimeline
          dates={bodyComp.dates}
          bodyFatPct={bodyComp.body_fat_pct}
          bodyFatPct7d={bodyComp.body_fat_pct_7d}
          daysToGoal={recomp?.days_to_goal_bf ?? null}
        />

        {hasSegmental && (
          <MuscleGrowthRadar
            current={buildRadar(lastIdx)}
            baseline={buildRadar(firstIdx)}
          />
        )}
      </div>
    </div>
  );
}
