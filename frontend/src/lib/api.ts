/** Thin wrapper around fetch for the backend API. */

const BASE = '/api';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...init?.headers },
    ...init,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json();
}

function qs(params: Record<string, string | number | null | undefined>): string {
  const entries = Object.entries(params).filter(([, v]) => v != null);
  if (!entries.length) return '';
  return '?' + entries.map(([k, v]) => `${k}=${encodeURIComponent(String(v))}`).join('&');
}

// ── Datasets ──────────────────────────────────────────────────────
import type {
  AnalysisSummary,
  BodyCompData,
  CorrelationsData,
  Dataset,
  ExerciseProgression,
  MetricsResponse,
  RecompStatus,
  RecoveryData,
  RunningData,
  SleepData,
  StrengthData,
  TrainingLoadData,
  TrendInfo,
  WellnessData,
  WorkoutRow,
} from '../types/metrics';

export async function uploadFiles(appleHealth?: File, fitbod?: File) {
  const form = new FormData();
  if (appleHealth) form.append('apple_health', appleHealth);
  if (fitbod) form.append('fitbod', fitbod);

  const res = await fetch(`${BASE}/upload`, { method: 'POST', body: form });
  if (!res.ok) throw new Error(await res.text());
  return res.json() as Promise<{ dataset_id: number; status: string; message: string }>;
}

export const getDatasets = () => request<Dataset[]>('/datasets');
export const getDataset = (id: number) => request<Dataset>(`/datasets/${id}`);
export const deleteDataset = (id: number) =>
  request<{ ok: boolean }>(`/datasets/${id}`, { method: 'DELETE' });

// ── Metrics ───────────────────────────────────────────────────────
type DateFilter = { dataset_id: number; start?: string; end?: string };

export const getDailyMetrics = (p: DateFilter) =>
  request<MetricsResponse>(`/metrics/daily${qs(p)}`);

export const getBodyComp = (p: DateFilter) =>
  request<BodyCompData>(`/metrics/body-comp${qs(p)}`);

export const getRecovery = (p: DateFilter) =>
  request<RecoveryData>(`/metrics/recovery${qs(p)}`);

export const getSleep = (p: DateFilter) =>
  request<SleepData>(`/metrics/sleep${qs(p)}`);

export const getTrainingLoad = (p: DateFilter) =>
  request<TrainingLoadData>(`/metrics/training-load${qs(p)}`);

export const getRunning = (p: DateFilter) =>
  request<RunningData>(`/metrics/running${qs(p)}`);

export const getWellness = (p: DateFilter) =>
  request<WellnessData>(`/metrics/wellness${qs(p)}`);

export const getWorkouts = (p: DateFilter) =>
  request<WorkoutRow[]>(`/workouts${qs(p)}`);

export const getStrength = (p: DateFilter) =>
  request<StrengthData>(`/strength${qs(p)}`);

export const getExerciseProgression = (p: DateFilter & { top_n?: number }) =>
  request<ExerciseProgression[]>(`/strength/exercises${qs(p)}`);

// ── Analysis ──────────────────────────────────────────────────────
export const getTrends = (p: DateFilter) =>
  request<TrendInfo[]>(`/analysis/trends${qs(p)}`);

export const getRecomp = (p: DateFilter & { bf_goal?: number }) =>
  request<RecompStatus | null>(`/analysis/recomp${qs(p)}`);

export const getCorrelations = (p: DateFilter) =>
  request<CorrelationsData>(`/analysis/correlations${qs(p)}`);

export const getSummary = (p: DateFilter) =>
  request<AnalysisSummary>(`/analysis/summary${qs(p)}`);
