import { useApi } from '../hooks/useApi';
import { getRunning } from '../lib/api';
import RunningFormChart from '../components/dashboard/RunningFormChart';
import type { Dataset } from '../types/metrics';

interface Props { dataset: Dataset; start: string; end: string }

export default function RunningPage({ dataset, start, end }: Props) {
  const { data } = useApi(() => getRunning({ dataset_id: dataset.id, start, end }), [dataset.id, start, end]);
  if (!data) return <div className="text-center py-12 text-sm" style={{ color: 'var(--sub)' }}>Loading...</div>;
  return (
    <div className="space-y-6">
      <h1 className="text-xl font-bold" style={{ color: 'var(--text)' }}>Running Form</h1>
      <RunningFormChart dates={data.dates} run_power_w={data.run_power_w} run_cadence_spm={data.run_cadence_spm} run_stride_m={data.run_stride_m} run_gct_ms={data.run_gct_ms} run_form_score={data.run_form_score} />
    </div>
  );
}
