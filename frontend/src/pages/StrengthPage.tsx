import { useApi } from '../hooks/useApi';
import { getStrength, getExerciseProgression } from '../lib/api';
import StrengthChart from '../components/dashboard/StrengthChart';
import ProgressiveOverloadTracker from '../components/recomp/ProgressiveOverloadTracker';
import VolumeHeatmap from '../components/recomp/VolumeHeatmap';
import type { Dataset } from '../types/metrics';

interface Props {
  dataset: Dataset;
  start: string;
  end: string;
}

export default function StrengthPage({ dataset, start, end }: Props) {
  const params = { dataset_id: dataset.id, start, end };
  const { data: strength } = useApi(() => getStrength(params), [dataset.id, start, end]);
  const { data: exercises } = useApi(() => getExerciseProgression({ ...params, top_n: 10 }), [dataset.id, start, end]);

  if (!strength) {
    return <div className="text-center py-12 text-sm" style={{ color: 'var(--sub)' }}>Loading strength data...</div>;
  }

  return (
    <div className="space-y-6">
      <StrengthChart daily={strength.daily} volume_by_muscle={strength.volume_by_muscle} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {exercises && exercises.length > 0 && (
          <ProgressiveOverloadTracker exercises={exercises.slice(0, 6)} />
        )}

        <VolumeHeatmap data={strength.daily} />
      </div>
    </div>
  );
}
