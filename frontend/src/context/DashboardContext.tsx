import { createContext, useContext, useReducer, type ReactNode } from 'react';
import type { DailyRecord, DashboardSection, SummaryResponse, StrengthRecord, StrengthProgression, WorkoutRecord, InsightsData } from '../types/metrics';

interface State {
  /** Whether data has been uploaded and parsed. */
  hasData: boolean;
  loading: boolean;
  error: string | null;

  /** Available date range from the uploaded data. */
  fullRange: { start: string; end: string } | null;
  /** Currently selected date range for filtering. */
  selectedRange: { start: string; end: string } | null;

  /** All daily metric records (filtered by selectedRange). */
  metrics: DailyRecord[];
  summary: SummaryResponse | null;
  workouts: WorkoutRecord[];
  strength: StrengthRecord[];
  strengthProgression: StrengthProgression[];
  insights: InsightsData | null;

  /** Currently active section in the sidebar. */
  activeSection: DashboardSection;

  /** List of available metric names. */
  metricsAvailable: string[];
}

type Action =
  | { type: 'SET_LOADING'; loading: boolean }
  | { type: 'SET_ERROR'; error: string }
  | { type: 'SET_UPLOADED'; fullRange: { start: string; end: string }; metricsAvailable: string[] }
  | { type: 'SET_RANGE'; range: { start: string; end: string } }
  | { type: 'SET_METRICS'; metrics: DailyRecord[] }
  | { type: 'SET_SUMMARY'; summary: SummaryResponse }
  | { type: 'SET_WORKOUTS'; workouts: WorkoutRecord[] }
  | { type: 'SET_STRENGTH'; strength: StrengthRecord[]; progression: StrengthProgression[] }
  | { type: 'SET_INSIGHTS'; insights: InsightsData }
  | { type: 'SET_SECTION'; section: DashboardSection }
  | { type: 'CLEAR' };

const initialState: State = {
  hasData: false,
  loading: false,
  error: null,
  fullRange: null,
  selectedRange: null,
  metrics: [],
  summary: null,
  workouts: [],
  strength: [],
  strengthProgression: [],
  insights: null,
  activeSection: 'overview',
  metricsAvailable: [],
};

function reducer(state: State, action: Action): State {
  switch (action.type) {
    case 'SET_LOADING':
      return { ...state, loading: action.loading, error: null };
    case 'SET_ERROR':
      return { ...state, loading: false, error: action.error };
    case 'SET_UPLOADED':
      return {
        ...state,
        hasData: true,
        loading: false,
        fullRange: action.fullRange,
        selectedRange: action.fullRange,
        metricsAvailable: action.metricsAvailable,
      };
    case 'SET_RANGE':
      return { ...state, selectedRange: action.range };
    case 'SET_METRICS':
      return { ...state, metrics: action.metrics, loading: false };
    case 'SET_SUMMARY':
      return { ...state, summary: action.summary };
    case 'SET_WORKOUTS':
      return { ...state, workouts: action.workouts };
    case 'SET_STRENGTH':
      return { ...state, strength: action.strength, strengthProgression: action.progression };
    case 'SET_INSIGHTS':
      return { ...state, insights: action.insights };
    case 'SET_SECTION':
      return { ...state, activeSection: action.section };
    case 'CLEAR':
      return initialState;
    default:
      return state;
  }
}

const DashboardContext = createContext<{
  state: State;
  dispatch: React.Dispatch<Action>;
}>({ state: initialState, dispatch: () => {} });

export function DashboardProvider({ children }: { children: ReactNode }) {
  const [state, dispatch] = useReducer(reducer, initialState);
  return (
    <DashboardContext.Provider value={{ state, dispatch }}>
      {children}
    </DashboardContext.Provider>
  );
}

export function useDashboard() {
  return useContext(DashboardContext);
}
