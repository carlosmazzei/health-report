import { useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useDashboard } from '../../context/DashboardContext';
import { useRefreshData } from '../../hooks/useMetrics';

const presets = [
  { label: '30d', days: 30 },
  { label: '90d', days: 90 },
  { label: '6m', days: 183 },
  { label: '1y', days: 365 },
  { label: 'All', days: 0 },
] as const;

function formatDate(d: Date): string {
  return d.toISOString().slice(0, 10);
}

export default function Header() {
  const navigate = useNavigate();
  const { state, dispatch } = useDashboard();
  const refresh = useRefreshData();

  const start = state.selectedRange?.start ?? '';
  const end = state.selectedRange?.end ?? '';

  const setRange = useCallback(
    (newStart: string, newEnd: string) => {
      dispatch({ type: 'SET_RANGE', range: { start: newStart, end: newEnd } });
      refresh(newStart, newEnd);
    },
    [dispatch, refresh],
  );

  const handlePreset = useCallback(
    (days: number) => {
      if (days === 0 && state.fullRange) {
        setRange(state.fullRange.start, state.fullRange.end);
        return;
      }
      const endDate = state.fullRange?.end
        ? new Date(state.fullRange.end)
        : new Date();
      const startDate = new Date(endDate);
      startDate.setDate(startDate.getDate() - days);
      setRange(formatDate(startDate), formatDate(endDate));
    },
    [state.fullRange, setRange],
  );

  return (
    <header className="flex items-center justify-between border-b border-[#272B42] bg-[#12141F] px-6 py-3">
      {/* Left: Title */}
      <h1 className="text-lg font-bold text-[#E8EDF8]">Fitness Dashboard</h1>

      {/* Right: Controls */}
      <div className="flex items-center gap-4">
        {/* Presets */}
        <div className="flex items-center gap-1">
          {presets.map((p) => (
            <button
              key={p.label}
              onClick={() => handlePreset(p.days)}
              className="rounded px-2.5 py-1 text-xs font-medium text-[#6B7594] transition-colors hover:bg-[#1A1D2E] hover:text-[#E8EDF8]"
            >
              {p.label}
            </button>
          ))}
        </div>

        {/* Date range */}
        <div className="flex items-center gap-2">
          <input
            type="date"
            value={start}
            onChange={(e) => setRange(e.target.value, end)}
            className="rounded border border-[#272B42] bg-[#1A1D2E] px-2 py-1 text-xs text-[#E8EDF8] outline-none focus:border-[#4F9EFF]"
          />
          <span className="text-xs text-[#6B7594]">to</span>
          <input
            type="date"
            value={end}
            onChange={(e) => setRange(start, e.target.value)}
            className="rounded border border-[#272B42] bg-[#1A1D2E] px-2 py-1 text-xs text-[#E8EDF8] outline-none focus:border-[#4F9EFF]"
          />
        </div>

        {/* New Upload */}
        <button
          onClick={() => {
            dispatch({ type: 'CLEAR' });
            navigate('/upload');
          }}
          className="flex items-center gap-1.5 rounded-lg border border-[#272B42] px-3 py-1.5 text-xs font-medium text-[#6B7594] transition-colors hover:border-[#4F9EFF] hover:text-[#4F9EFF]"
        >
          <svg
            className="h-3.5 w-3.5"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12"
            />
          </svg>
          New Upload
        </button>
      </div>
    </header>
  );
}
