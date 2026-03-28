import { CheckCircle, AlertCircle, Loader2, X } from 'lucide-react';
import { useUploadProgress } from '../../hooks/useUploadProgress';

export default function ProcessingBar() {
  const { progress, reset } = useUploadProgress();

  if (progress.status === 'idle') return null;

  const isActive = progress.status === 'uploading' || progress.status === 'processing';
  const isDone = progress.status === 'ready';
  const isError = progress.status === 'error';

  return (
    <div
      className="relative border-b"
      style={{
        background: 'var(--panel)',
        borderColor: 'var(--border)',
      }}
    >
      {/* Progress bar track */}
      <div className="h-1 w-full" style={{ background: 'var(--border)' }}>
        <div
          className="h-full transition-all duration-500 ease-out"
          style={{
            width: `${progress.pct}%`,
            background: isError
              ? 'var(--red)'
              : isDone
                ? 'var(--green)'
                : 'var(--accent)',
          }}
        />
      </div>

      {/* Info row */}
      <div className="flex items-center justify-between px-6 py-2">
        <div className="flex items-center gap-3">
          {isActive && (
            <Loader2 size={14} className="animate-spin" style={{ color: 'var(--accent)' }} />
          )}
          {isDone && <CheckCircle size={14} style={{ color: 'var(--green)' }} />}
          {isError && <AlertCircle size={14} style={{ color: 'var(--red)' }} />}

          <span className="text-xs font-medium" style={{ color: 'var(--text)' }}>
            {progress.stage || 'Processing...'}
          </span>

          {isActive && (
            <span
              className="text-xs tabular-nums"
              style={{ color: 'var(--sub)' }}
            >
              {progress.pct}%
            </span>
          )}
        </div>

        {/* Dismiss button for terminal states */}
        {(isDone || isError) && (
          <button
            onClick={reset}
            className="p-1 rounded hover:opacity-80 transition-opacity"
            style={{ color: 'var(--sub)' }}
            aria-label="Dismiss"
          >
            <X size={14} />
          </button>
        )}
      </div>
    </div>
  );
}
