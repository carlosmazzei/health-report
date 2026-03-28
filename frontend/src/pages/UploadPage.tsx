import { useState, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useDashboard } from '../context/DashboardContext';
import { useRefreshData } from '../hooks/useMetrics';
import { uploadFiles } from '../api/client';
import FileDropzone from '../components/upload/FileDropzone';

export default function UploadPage() {
  const navigate = useNavigate();
  const { dispatch } = useDashboard();
  const refresh = useRefreshData();

  const [zipFile, setZipFile] = useState<File | null>(null);
  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canSubmit = zipFile !== null && startDate !== '' && endDate !== '';

  const handleUpload = useCallback(async () => {
    if (!zipFile || !startDate || !endDate) return;

    setLoading(true);
    setError(null);

    try {
      const res = await uploadFiles(zipFile, startDate, endDate, csvFile ?? undefined);

      dispatch({
        type: 'SET_UPLOADED',
        fullRange: res.date_range,
        metricsAvailable: res.metrics_available,
      });

      await refresh(res.date_range.start, res.date_range.end);

      navigate('/dashboard');
    } catch (err: any) {
      setError(err.message ?? 'Upload failed');
    } finally {
      setLoading(false);
    }
  }, [zipFile, csvFile, startDate, endDate, dispatch, refresh, navigate]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#08090F] p-4">
      <div className="w-full max-w-lg rounded-xl border border-[#272B42] bg-[#12141F] p-8 shadow-2xl">
        {/* Logo / Title */}
        <div className="mb-8 flex flex-col items-center gap-2">
          <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-[#4F9EFF]/15">
            <svg
              className="h-7 w-7 text-[#4F9EFF]"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z"
              />
            </svg>
          </div>
          <h1 className="text-2xl font-bold text-[#E8EDF8]">Fitness Dashboard</h1>
          <p className="text-sm text-[#6B7594]">
            Upload your Apple Health export to get started
          </p>
        </div>

        {/* Dropzones */}
        <div className="mb-6 flex flex-col gap-4">
          <FileDropzone
            label="Apple Health Export"
            accept={{ 'application/zip': ['.zip'] }}
            file={zipFile}
            onDrop={setZipFile}
          />
          <FileDropzone
            label="Fitbod Export"
            accept={{ 'text/csv': ['.csv'] }}
            file={csvFile}
            onDrop={setCsvFile}
            optional
          />
        </div>

        {/* Date range */}
        <div className="mb-6 grid grid-cols-2 gap-4">
          <div className="flex flex-col gap-1">
            <label className="text-xs font-medium text-[#6B7594]">Start Date</label>
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="rounded-lg border border-[#272B42] bg-[#1A1D2E] px-3 py-2 text-sm text-[#E8EDF8] outline-none focus:border-[#4F9EFF]"
            />
          </div>
          <div className="flex flex-col gap-1">
            <label className="text-xs font-medium text-[#6B7594]">End Date</label>
            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="rounded-lg border border-[#272B42] bg-[#1A1D2E] px-3 py-2 text-sm text-[#E8EDF8] outline-none focus:border-[#4F9EFF]"
            />
          </div>
        </div>

        {/* Error */}
        {error && (
          <div className="mb-4 rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-2 text-sm text-red-400">
            {error}
          </div>
        )}

        {/* Upload button */}
        <button
          onClick={handleUpload}
          disabled={!canSubmit || loading}
          className="flex w-full items-center justify-center gap-2 rounded-lg bg-[#4F9EFF] px-4 py-3 text-sm font-semibold text-white transition-colors hover:bg-[#3D8BE6] disabled:cursor-not-allowed disabled:opacity-40"
        >
          {loading ? (
            <>
              <svg
                className="h-4 w-4 animate-spin"
                fill="none"
                viewBox="0 0 24 24"
              >
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                />
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
                />
              </svg>
              <span>Processing...</span>
            </>
          ) : (
            <span>Upload &amp; Analyze</span>
          )}
        </button>
      </div>
    </div>
  );
}
