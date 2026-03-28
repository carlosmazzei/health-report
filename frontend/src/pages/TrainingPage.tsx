import { useApi } from '../hooks/useApi';
import { getTrainingLoad } from '../lib/api';
import TrainingLoadChart from '../components/dashboard/TrainingLoadChart';
import type { Dataset } from '../types/metrics';

interface Props { dataset: Dataset; start: string; end: string }

export default function TrainingPage({ dataset, start, end }: Props) {
  const { data } = useApi(() => getTrainingLoad({ dataset_id: dataset.id, start, end }), [dataset.id, start, end]);
  if (!data) return <div className="text-center py-12 text-sm" style={{ color: 'var(--sub)' }}>Loading...</div>;
  return (
    <div className="space-y-6">
      <h1 className="text-xl font-bold" style={{ color: 'var(--text)' }}>Training Load</h1>
      <TrainingLoadChart dates={data.dates} workout_load={data.workout_load} acwr={data.acwr} acwr_acute={data.acwr_acute} acwr_chronic={data.acwr_chronic} />
    </div>
  );
}
