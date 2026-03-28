import type { Dataset } from '../../types/metrics';

interface Props {
  dataset: Dataset | null;
  start: string;
  end: string;
  onStartChange: (v: string) => void;
  onEndChange: (v: string) => void;
}

export default function Header({ dataset, start, end, onStartChange, onEndChange }: Props) {
  return (
    <header
      className="sticky top-0 z-10 flex items-center justify-between px-6 py-3 border-b"
      style={{ background: 'var(--panel)', borderColor: 'var(--border)' }}
    >
      <div className="flex items-center gap-3">
        {dataset ? (
          <>
            <span
              className="inline-block w-2 h-2 rounded-full"
              style={{
                background: dataset.status === 'ready' ? 'var(--green)' : dataset.status === 'error' ? 'var(--red)' : 'var(--yellow)',
              }}
            />
            <span className="text-sm font-medium" style={{ color: 'var(--text)' }}>
              {dataset.name}
            </span>
            <span className="text-xs" style={{ color: 'var(--sub)' }}>
              {dataset.record_count.toLocaleString()} records
            </span>
          </>
        ) : (
          <span className="text-sm" style={{ color: 'var(--sub)' }}>No dataset loaded</span>
        )}
      </div>

      <div className="flex items-center gap-2">
        <label className="text-xs" style={{ color: 'var(--sub)' }}>From</label>
        <input
          type="date"
          value={start}
          onChange={(e) => onStartChange(e.target.value)}
          className="rounded-md px-2 py-1 text-sm border-0 outline-none"
          style={{ background: 'var(--card)', color: 'var(--text)' }}
        />
        <label className="text-xs" style={{ color: 'var(--sub)' }}>To</label>
        <input
          type="date"
          value={end}
          onChange={(e) => onEndChange(e.target.value)}
          className="rounded-md px-2 py-1 text-sm border-0 outline-none"
          style={{ background: 'var(--card)', color: 'var(--text)' }}
        />
      </div>
    </header>
  );
}
