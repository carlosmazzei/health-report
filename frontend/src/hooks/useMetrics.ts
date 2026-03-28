/** Hook to fetch and refresh all dashboard data when date range changes. */

import { useCallback } from 'react';
import { useDashboard } from '../context/DashboardContext';
import {
  fetchMetrics,
  fetchSummary,
  fetchWorkouts,
  fetchStrength,
  fetchStrengthProgression,
  fetchInsights,
} from '../api/client';

export function useRefreshData() {
  const { state, dispatch } = useDashboard();

  const refresh = useCallback(
    async (start?: string, end?: string) => {
      const s = start ?? state.selectedRange?.start;
      const e = end ?? state.selectedRange?.end;

      dispatch({ type: 'SET_LOADING', loading: true });
      try {
        const [metrics, summary, workouts, strength, progression, insights] =
          await Promise.all([
            fetchMetrics(s, e),
            fetchSummary(s, e),
            fetchWorkouts(s, e),
            fetchStrength(s, e),
            fetchStrengthProgression(s, e),
            fetchInsights(s, e),
          ]);

        dispatch({ type: 'SET_METRICS', metrics });
        dispatch({ type: 'SET_SUMMARY', summary });
        dispatch({ type: 'SET_WORKOUTS', workouts });
        dispatch({ type: 'SET_STRENGTH', strength, progression });
        dispatch({ type: 'SET_INSIGHTS', insights });
      } catch (err: any) {
        dispatch({ type: 'SET_ERROR', error: err.message });
      }
    },
    [state.selectedRange, dispatch],
  );

  return refresh;
}
