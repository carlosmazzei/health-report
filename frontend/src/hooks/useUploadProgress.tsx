import { createContext, useCallback, useContext, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import type { Dataset } from '../types/metrics';

export interface ProgressState {
  active: boolean;
  datasetId: number | null;
  pct: number;
  stage: string;
  status: 'idle' | 'uploading' | 'processing' | 'ready' | 'error';
  error?: string;
}

interface UploadProgressContextValue {
  progress: ProgressState;
  /** Start tracking a dataset being processed. Connects SSE. */
  startTracking: (datasetId: number) => void;
  /** Mark upload phase (before processing begins). */
  setUploading: () => void;
  /** Reset to idle. */
  reset: () => void;
}

const initial: ProgressState = {
  active: false,
  datasetId: null,
  pct: 0,
  stage: '',
  status: 'idle',
};

const Ctx = createContext<UploadProgressContextValue>({
  progress: initial,
  startTracking: () => {},
  setUploading: () => {},
  reset: () => {},
});

export function UploadProgressProvider({
  children,
  onDatasetReady,
}: {
  children: ReactNode;
  onDatasetReady: (ds: Dataset) => void;
}) {
  const [progress, setProgress] = useState<ProgressState>(initial);
  const esRef = useRef<EventSource | null>(null);

  const cleanup = useCallback(() => {
    if (esRef.current) {
      esRef.current.close();
      esRef.current = null;
    }
  }, []);

  const setUploading = useCallback(() => {
    setProgress({
      active: true,
      datasetId: null,
      pct: 0,
      stage: 'Uploading files...',
      status: 'uploading',
    });
  }, []);

  const reset = useCallback(() => {
    cleanup();
    setProgress(initial);
  }, [cleanup]);

  const startTracking = useCallback(
    (datasetId: number) => {
      cleanup();

      setProgress({
        active: true,
        datasetId,
        pct: 0,
        stage: 'Starting processing...',
        status: 'processing',
      });

      const es = new EventSource(`/api/datasets/${datasetId}/progress`);
      esRef.current = es;

      es.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);

          if (data.error) {
            setProgress((prev) => ({
              ...prev,
              status: 'error',
              error: data.error,
              active: false,
            }));
            es.close();
            return;
          }

          setProgress((prev) => ({
            ...prev,
            pct: data.pct,
            stage: data.stage,
            status: data.status === 'ready' ? 'ready' : data.status === 'error' ? 'error' : 'processing',
            error: data.status === 'error' ? data.stage : undefined,
            active: data.status === 'processing',
          }));

          if (data.status === 'ready') {
            es.close();
            // Fetch full dataset and notify app
            fetch(`/api/datasets/${datasetId}`)
              .then((r) => r.json())
              .then((ds: Dataset) => onDatasetReady(ds))
              .catch(() => {});
          } else if (data.status === 'error') {
            es.close();
          }
        } catch {
          // ignore parse errors
        }
      };

      es.onerror = () => {
        // SSE connection lost — keep state, it will auto-reconnect
      };
    },
    [cleanup, onDatasetReady],
  );

  return (
    <Ctx.Provider value={{ progress, startTracking, setUploading, reset }}>
      {children}
    </Ctx.Provider>
  );
}

export function useUploadProgress() {
  return useContext(Ctx);
}
