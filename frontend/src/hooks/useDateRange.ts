import { useCallback, useState } from 'react';

export interface DateRange {
  start: string;
  end: string;
}

const STORAGE_KEY = 'hr_date_range';

function loadStored(): DateRange | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) return JSON.parse(raw);
  } catch { /* ignore */ }
  return null;
}

export function useDateRange() {
  const [range, setRangeState] = useState<DateRange | null>(loadStored);

  const setRange = useCallback((r: DateRange) => {
    setRangeState(r);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(r));
  }, []);

  return { range, setRange };
}
