import { useApi } from '../hooks/useApi';
import { getSleep } from '../lib/api';
import SleepChart from '../components/dashboard/SleepChart';
import type { Dataset } from '../types/metrics';

interface Props { dataset: Dataset; start: string; end: string }

export default function SleepPage({ dataset, start, end }: Props) {
  const { data } = useApi(() => getSleep({ dataset_id: dataset.id, start, end }), [dataset.id, start, end]);
  if (!data) return <div className="text-center py-12 text-sm" style={{ color: 'var(--sub)' }}>Loading...</div>;
  return (
    <div className="space-y-6">
      <h1 className="text-xl font-bold" style={{ color: 'var(--text)' }}>Sleep Analysis</h1>
      <SleepChart dates={data.dates} sleep_rem_min={data.sleep_rem_min} sleep_core_min={data.sleep_core_min} sleep_deep_min={data.sleep_deep_min} sleep_awake_min={data.sleep_awake_min} sleep_efficiency={data.sleep_efficiency} />
    </div>
  );
}
