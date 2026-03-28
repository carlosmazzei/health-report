import { useApi } from '../hooks/useApi';
import { getWellness } from '../lib/api';
import WellnessChart from '../components/dashboard/WellnessChart';
import type { Dataset } from '../types/metrics';

interface Props { dataset: Dataset; start: string; end: string }

export default function WellnessPage({ dataset, start, end }: Props) {
  const { data } = useApi(() => getWellness({ dataset_id: dataset.id, start, end }), [dataset.id, start, end]);
  if (!data) return <div className="text-center py-12 text-sm" style={{ color: 'var(--sub)' }}>Loading...</div>;
  return (
    <div className="space-y-6">
      <h1 className="text-xl font-bold" style={{ color: 'var(--text)' }}>Wellness & Activity</h1>
      <WellnessChart dates={data.dates} steps={data.steps} active_cal={data.active_cal} exercise_min={data.exercise_min} stand_min={data.stand_min} daylight_min={data.daylight_min} mindful_min={data.mindful_min} flights={data.flights} />
    </div>
  );
}
