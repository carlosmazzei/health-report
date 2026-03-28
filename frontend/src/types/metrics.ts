/** TypeScript interfaces for health metrics data. */

export interface DailyRecord {
  date: string;
  [key: string]: string | number | null;
}

export interface MetricSummary {
  metric: string;
  current: number | null;
  previous: number | null;
  delta: number | null;
  delta_pct: number | null;
  avg: number | null;
  min_val: number | null;
  max_val: number | null;
}

export interface SummaryResponse {
  period: { start: string; end: string };
  summaries: MetricSummary[];
}

export interface UploadResponse {
  session_id: string;
  date_range: { start: string; end: string };
  metrics_available: string[];
  row_count: number;
}

export interface WorkoutRecord {
  date: string;
  type: string;
  duration_min: number;
  calories: number;
  distance_km?: number;
  [key: string]: string | number | undefined;
}

export interface StrengthRecord {
  date: string;
  type: string;
  duration_min: number;
  calories: number;
  muscle_group?: string;
  volume_kg?: number;
  e1rm?: number;
  exercise?: string;
  [key: string]: string | number | undefined;
}

export interface StrengthProgression {
  muscle_group: string;
  week: string;
  volume: number;
  prev_volume: number | null;
  change_pct: number | null;
}

export interface InsightsData {
  period: { start: string; end: string };
  body_composition?: {
    weight_start?: number;
    weight_end?: number;
    weight_delta?: number;
    lean_mass_start?: number;
    lean_mass_end?: number;
    lean_mass_delta?: number;
    body_fat_start?: number;
    body_fat_end?: number;
    body_fat_delta?: number;
  };
  recovery?: Record<string, { avg: number; trend: string; delta: number }>;
  sleep?: { avg_hours: number; avg_efficiency: number | null };
  training?: { avg_acwr: number; optimal_days: number; total_days: number };
}

/** Which panel/section is currently active in the sidebar. */
export type DashboardSection =
  | 'overview'
  | 'recomp'
  | 'body-composition'
  | 'strength'
  | 'recovery'
  | 'sleep'
  | 'training-load'
  | 'running'
  | 'wellness';
