/* Metric types shared between API and frontend */

export interface Dataset {
  id: number;
  name: string;
  created_at: string;
  status: 'processing' | 'ready' | 'error';
  progress_pct: number;
  progress_stage: string;
  error_message?: string;
  start_date?: string;
  end_date?: string;
  record_count: number;
  sleep_count: number;
  workout_count: number;
}

export interface MetricsResponse {
  dates: string[];
  series: Record<string, (number | null)[]>;
}

export interface BodyCompData {
  dates: string[];
  weight_kg: (number | null)[];
  body_fat_pct: (number | null)[];
  lean_mass_kg: (number | null)[];
  muscle_mass_kg: (number | null)[];
  weight_kg_7d: (number | null)[];
  body_fat_pct_7d: (number | null)[];
  lean_mass_kg_7d: (number | null)[];
  water_pct: (number | null)[];
  seg_muscle_l_arm: (number | null)[];
  seg_muscle_r_arm: (number | null)[];
  seg_muscle_trunk: (number | null)[];
  seg_muscle_l_leg: (number | null)[];
  seg_muscle_r_leg: (number | null)[];
}

export interface RecoveryData {
  dates: string[];
  rhr: (number | null)[];
  hrv: (number | null)[];
  vo2max: (number | null)[];
  wrist_temp_delta: (number | null)[];
  hr_recovery: (number | null)[];
  rhr_7d: (number | null)[];
  hrv_7d: (number | null)[];
  vo2max_7d: (number | null)[];
}

export interface SleepData {
  dates: string[];
  sleep_rem_min: (number | null)[];
  sleep_core_min: (number | null)[];
  sleep_deep_min: (number | null)[];
  sleep_awake_min: (number | null)[];
  sleep_total_min: (number | null)[];
  sleep_efficiency: (number | null)[];
  sleep_total_min_7d: (number | null)[];
  sleep_efficiency_7d: (number | null)[];
}

export interface TrainingLoadData {
  dates: string[];
  workout_load: (number | null)[];
  acwr_acute: (number | null)[];
  acwr_chronic: (number | null)[];
  acwr: (number | null)[];
}

export interface RunningData {
  dates: string[];
  run_power_w: (number | null)[];
  run_cadence_spm: (number | null)[];
  run_stride_m: (number | null)[];
  run_vert_osc_cm: (number | null)[];
  run_gct_ms: (number | null)[];
  run_form_score: (number | null)[];
}

export interface WellnessData {
  dates: string[];
  steps: (number | null)[];
  active_cal: (number | null)[];
  exercise_min: (number | null)[];
  stand_min: (number | null)[];
  daylight_min: (number | null)[];
  mindful_min: (number | null)[];
  flights: (number | null)[];
}

export interface WorkoutRow {
  date: string;
  workout_type: string | null;
  duration_min: number | null;
  calories: number | null;
  distance_km: number | null;
  avg_hr: number | null;
  max_hr: number | null;
}

export interface StrengthDayRow {
  date: string;
  total_volume_kg: number;
  max_e1rm: number;
  total_sets: number;
  muscle_groups: string[];
}

export interface StrengthData {
  daily: StrengthDayRow[];
  volume_by_muscle: Record<string, number>;
}

export interface ExerciseProgression {
  exercise: string;
  dates: string[];
  e1rm: (number | null)[];
  volume: (number | null)[];
}

export interface TrendInfo {
  metric: string;
  direction: 'improving' | 'declining' | 'stable';
  rate_per_month: number;
  percent_change: number;
  p_value: number;
  baseline: number;
  current: number;
}

export interface RecompStatus {
  is_recomposition: boolean;
  score: number;
  lean_mass_delta_kg: number;
  body_fat_delta_pct: number;
  weight_delta_kg: number;
  lean_mass_ratio: number;
  days_to_goal_bf: number | null;
  projected_lean_3m_kg: number | null;
}

export interface CorrelationPair {
  metric1: string;
  metric2: string;
  r: number;
  p_value: number;
}

export interface CorrelationsData {
  labels: string[];
  matrix: (number | null)[][];
  significant: CorrelationPair[];
}

export interface AnalysisSummary {
  overall_score: number;
  fitness_rating: string;
  body_comp_rating: string;
  strength_rating: string;
  most_improved: string;
  needs_attention: string;
  recommendations: string[];
  trends: TrendInfo[];
  recomp: RecompStatus | null;
}
