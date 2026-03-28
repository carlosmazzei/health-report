import { useApi } from '../hooks/useApi';
import { getCorrelations } from '../lib/api';
import CorrelationHeatmap from '../components/dashboard/CorrelationHeatmap';
import type { Dataset } from '../types/metrics';

interface Props { dataset: Dataset; start: string; end: string }

export default function CorrelationsPage({ dataset, start, end }: Props) {
  const { data } = useApi(() => getCorrelations({ dataset_id: dataset.id, start, end }), [dataset.id, start, end]);
  if (!data) return <div className="text-center py-12 text-sm" style={{ color: 'var(--sub)' }}>Loading...</div>;
  return (
    <div className="space-y-6">
      <h1 className="text-xl font-bold" style={{ color: 'var(--text)' }}>Metric Correlations</h1>
      <CorrelationHeatmap labels={data.labels} matrix={data.matrix} significant={data.significant} />
    </div>
  );
}
