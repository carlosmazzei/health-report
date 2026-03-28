import { useEffect, useState } from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import Sidebar from './components/layout/Sidebar';
import Header from './components/layout/Header';
import ProcessingBar from './components/layout/ProcessingBar';
import UploadPage from './pages/UploadPage';
import DashboardPage from './pages/DashboardPage';
import BodyCompPage from './pages/BodyCompPage';
import StrengthPage from './pages/StrengthPage';
import RecoveryPage from './pages/RecoveryPage';
import SleepPage from './pages/SleepPage';
import TrainingPage from './pages/TrainingPage';
import RunningPage from './pages/RunningPage';
import WellnessPage from './pages/WellnessPage';
import RecompPage from './pages/RecompPage';
import CorrelationsPage from './pages/CorrelationsPage';
import { getDatasets } from './lib/api';
import { useDateRange } from './hooks/useDateRange';
import { UploadProgressProvider } from './hooks/useUploadProgress';
import type { Dataset } from './types/metrics';

export default function App() {
  const [dataset, setDataset] = useState<Dataset | null>(null);
  const { range, setRange } = useDateRange();

  // Auto-load most recent dataset on mount
  useEffect(() => {
    getDatasets()
      .then((list) => {
        const ready = list.find((d) => d.status === 'ready');
        if (ready) {
          setDataset(ready);
          if (!range && ready.start_date && ready.end_date) {
            setRange({ start: ready.start_date, end: ready.end_date });
          }
        }
      })
      .catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const start = range?.start ?? '';
  const end = range?.end ?? '';

  const handleDatasetReady = (ds: Dataset) => {
    setDataset(ds);
    if (ds.start_date && ds.end_date) {
      setRange({ start: ds.start_date, end: ds.end_date });
    }
  };

  // Common page props
  const pageProps = dataset ? { dataset, start, end } : null;

  return (
    <BrowserRouter>
      <UploadProgressProvider onDatasetReady={handleDatasetReady}>
        <div className="flex min-h-screen">
          <Sidebar />
          <div className="flex-1 ml-56">
            <Header
              dataset={dataset}
              start={start}
              end={end}
              onStartChange={(v) => setRange({ start: v, end })}
              onEndChange={(v) => setRange({ start, end: v })}
            />
            <ProcessingBar />
            <main className="p-6">
              <Routes>
                <Route
                  path="/"
                  element={
                    pageProps ? (
                      <DashboardPage {...pageProps} />
                    ) : (
                      <EmptyState />
                    )
                  }
                />
                <Route path="/upload" element={<UploadPage />} />
                <Route path="/body-comp" element={pageProps ? <BodyCompPage {...pageProps} /> : <EmptyState />} />
                <Route path="/strength" element={pageProps ? <StrengthPage {...pageProps} /> : <EmptyState />} />
                <Route path="/recovery" element={pageProps ? <RecoveryPage {...pageProps} /> : <EmptyState />} />
                <Route path="/sleep" element={pageProps ? <SleepPage {...pageProps} /> : <EmptyState />} />
                <Route path="/training" element={pageProps ? <TrainingPage {...pageProps} /> : <EmptyState />} />
                <Route path="/running" element={pageProps ? <RunningPage {...pageProps} /> : <EmptyState />} />
                <Route path="/wellness" element={pageProps ? <WellnessPage {...pageProps} /> : <EmptyState />} />
                <Route path="/recomp" element={pageProps ? <RecompPage {...pageProps} /> : <EmptyState />} />
                <Route path="/correlations" element={pageProps ? <CorrelationsPage {...pageProps} /> : <EmptyState />} />
              </Routes>
            </main>
          </div>
        </div>
      </UploadProgressProvider>
    </BrowserRouter>
  );
}

function EmptyState() {
  return (
    <div className="flex flex-col items-center justify-center py-24 text-center">
      <div className="text-6xl mb-4 opacity-20">&#9881;</div>
      <h2 className="text-lg font-semibold mb-2" style={{ color: 'var(--text)' }}>
        No Data Loaded
      </h2>
      <p className="text-sm max-w-md" style={{ color: 'var(--sub)' }}>
        Go to <a href="/upload" className="underline" style={{ color: 'var(--accent)' }}>Upload</a> to import your
        Apple Health export and Fitbod data.
      </p>
    </div>
  );
}
