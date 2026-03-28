import { useApi } from '../hooks/useApi';
import { getRecomp, getBodyComp, getStrength, getExerciseProgression } from '../lib/api';
import RecompTracker from '../components/recomp/RecompTracker';
import LeanMassProjection from '../components/recomp/LeanMassProjection';
import BodyFatTimeline from '../components/recomp/BodyFatTimeline';
import MuscleGrowthRadar from '../components/recomp/MuscleGrowthRadar';
import StrengthToMassRatio from '../components/recomp/StrengthToMassRatio';
import ProgressiveOverloadTracker from '../components/recomp/ProgressiveOverloadTracker';
import VolumeHeatmap from '../components/recomp/VolumeHeatmap';
import type { Dataset } from '../types/metrics';

interface Props {
  dataset: Dataset;
  start: string;
  end: string;
}

export default function RecompPage({ dataset, start, end }: Props) {
  const params = { dataset_id: dataset.id, start, end };
  const { data: recomp } = useApi(() => getRecomp(params), [dataset.id, start, end]);
  const { data: bodyComp } = useApi(() => getBodyComp(params), [dataset.id, start, end]);
  const { data: strength } = useApi(() => getStrength(params), [dataset.id, start, end]);
  const { data: exercises } = useApi(() => getExerciseProgression({ ...params, top_n: 6 }), [dataset.id, start, end]);

  // Segmental radar
  const segFields = ['seg_muscle_l_arm', 'seg_muscle_r_arm', 'seg_muscle_trunk', 'seg_muscle_l_leg', 'seg_muscle_r_leg'] as const;
  const radarKeys = ['leftArm', 'rightArm', 'trunk', 'leftLeg', 'rightLeg'] as const;

  const buildRadar = (pickIdx: (arr: (number | null)[]) => number) => {
    if (!bodyComp) return null;
    const result: Record<string, number | null> = {};
    segFields.forEach((f, i) => {
      const arr = bodyComp[f];
      const j = pickIdx(arr);
      result[radarKeys[i]] = j >= 0 ? arr[j] : null;
    });
    return result as any;
  };

  const firstIdx = (arr: (number | null)[]) => arr.findIndex((v) => v != null);
  const lastIdx = (arr: (number | null)[]) => {
    for (let i = arr.length - 1; i >= 0; i--) if (arr[i] != null) return i;
    return -1;
  };

  const hasSegmental = bodyComp ? segFields.some((f) => bodyComp[f].some((v) => v != null)) : false;

  // Lean mass rate
  const lm = bodyComp?.lean_mass_kg.filter((v): v is number => v != null) ?? [];
  const lmRate = lm.length > 14 ? ((lm[lm.length - 1] - lm[0]) / lm.length) * 30 : null;

  // Strength to mass ratio data
  const e1rmDates = strength?.daily.map((d) => d.date) ?? [];
  const e1rmVals = strength?.daily.map((d) => d.max_e1rm) ?? [];

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-bold" style={{ color: 'var(--text)' }}>
        Body Recomposition Dashboard
      </h1>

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
        {bodyComp && (
          <LeanMassProjection
            dates={bodyComp.dates}
            leanMass={bodyComp.lean_mass_kg}
            leanMass7d={bodyComp.lean_mass_kg_7d}
            projectedLean3m={recomp?.projected_lean_3m_kg ?? null}
            ratePerMonth={lmRate}
          />
        )}

        {bodyComp && (
          <BodyFatTimeline
            dates={bodyComp.dates}
            bodyFatPct={bodyComp.body_fat_pct}
            bodyFatPct7d={bodyComp.body_fat_pct_7d}
            daysToGoal={recomp?.days_to_goal_bf ?? null}
          />
        )}

        {hasSegmental && (
          <MuscleGrowthRadar
            current={buildRadar(lastIdx)!}
            baseline={buildRadar(firstIdx)}
          />
        )}

        {bodyComp && strength && strength.daily.length > 0 && (
          <StrengthToMassRatio
            dates={e1rmDates}
            e1rm={e1rmVals}
            muscleMass={bodyComp.muscle_mass_kg}
          />
        )}
      </div>

      {exercises && exercises.length > 0 && (
        <ProgressiveOverloadTracker exercises={exercises} />
      )}

      {strength && strength.daily.length > 0 && (
        <VolumeHeatmap data={strength.daily} />
      )}
    </div>
  );
}
