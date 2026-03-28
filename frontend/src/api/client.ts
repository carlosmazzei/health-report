/** API client for the Fitness Dashboard backend. */

import type {
  DailyRecord,
  InsightsData,
  StrengthProgression,
  StrengthRecord,
  SummaryResponse,
  UploadResponse,
  WorkoutRecord,
} from '../types/metrics';

const BASE = '/api';

async function json<T>(url: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API error ${res.status}: ${body}`);
  }
  return res.json();
}

function qs(start?: string, end?: string): string {
  const params = new URLSearchParams();
  if (start) params.set('start', start);
  if (end) params.set('end', end);
  const s = params.toString();
  return s ? `?${s}` : '';
}

export async function uploadFiles(
  appleHealthZip: File,
  startDate: string,
  endDate: string,
  fitbodCsv?: File,
): Promise<UploadResponse> {
  const form = new FormData();
  form.append('apple_health_zip', appleHealthZip);
  form.append('start_date', startDate);
  form.append('end_date', endDate);
  if (fitbodCsv) form.append('fitbod_csv', fitbodCsv);

  const res = await fetch(`${BASE}/upload`, { method: 'POST', body: form });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`Upload failed: ${body}`);
  }
  return res.json();
}

export function fetchMetrics(start?: string, end?: string): Promise<DailyRecord[]> {
  return json(`${BASE}/metrics${qs(start, end)}`);
}

export function fetchSummary(start?: string, end?: string): Promise<SummaryResponse> {
  return json(`${BASE}/metrics/summary${qs(start, end)}`);
}

export function fetchWorkouts(start?: string, end?: string): Promise<WorkoutRecord[]> {
  return json(`${BASE}/workouts${qs(start, end)}`);
}

export function fetchStrength(start?: string, end?: string): Promise<StrengthRecord[]> {
  return json(`${BASE}/strength${qs(start, end)}`);
}

export function fetchStrengthProgression(
  start?: string,
  end?: string,
): Promise<StrengthProgression[]> {
  return json(`${BASE}/strength/progression${qs(start, end)}`);
}

export function fetchInsights(start?: string, end?: string): Promise<InsightsData> {
  return json(`${BASE}/insights${qs(start, end)}`);
}

export function fetchDateRange(): Promise<{ start: string; end: string }> {
  return json(`${BASE}/date-range`);
}
