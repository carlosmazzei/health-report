import { useApi } from '../hooks/useApi';
import { getRecovery } from '../lib/api';
import RecoveryChart from '../components/dashboard/RecoveryChart';
import type { Dataset } from '../types/metrics';

interface Props { dataset: Dataset; start: string; end: string }

export default function RecoveryPage({ dataset, start, end }: Props) {
  const { data } = useApi(() => getRecovery({ dataset_id: dataset.id, start, end }), [dataset.id, start, end]);
  if (!data) return <div className="text-center py-12 text-sm" style={{ color: 'var(--sub)' }}>Loading...</div>;
  return (
    <div className="space-y-6">
      <h1 className="text-xl font-bold" style={{ color: 'var(--text)' }}>Recovery Dashboard</h1>
      <RecoveryChart dates={data.dates} rhr={data.rhr} hrv={data.hrv} vo2max={data.vo2max} rhr_7d={data.rhr_7d} hrv_7d={data.hrv_7d} vo2max_7d={data.vo2max_7d} />
    </div>
  );
}
