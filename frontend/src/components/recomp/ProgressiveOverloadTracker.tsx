import { LineChart, Line, ResponsiveContainer } from 'recharts';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';

interface ExerciseData {
  exercise: string;
  dates: string[];
  volume: (number | null)[];
  e1rm: (number | null)[];
}

interface ProgressiveOverloadTrackerProps {
  exercises: ExerciseData[];
}

function getTrend(values: (number | null)[]): 'up' | 'down' | 'stable' {
  const valid = values.filter((v): v is number => v != null);
  if (valid.length < 8) return 'stable';

  const halfIdx = Math.floor(valid.length / 2);
  const first4 = valid.slice(0, Math.min(4, halfIdx));
  const last4 = valid.slice(-4);

  const avgFirst = first4.reduce((a, b) => a + b, 0) / first4.length;
  const avgLast = last4.reduce((a, b) => a + b, 0) / last4.length;

  const changePct = ((avgLast - avgFirst) / avgFirst) * 100;
  if (changePct > 3) return 'up';
  if (changePct < -3) return 'down';
  return 'stable';
}

function getOverloadStatus(volumes: (number | null)[]): 'overload' | 'stagnated' {
  const valid = volumes.filter((v): v is number => v != null);
  if (valid.length < 8) return 'stagnated';

  const first4Weeks = valid.slice(0, 4);
  const last4Weeks = valid.slice(-4);

  const avgFirst = first4Weeks.reduce((a, b) => a + b, 0) / first4Weeks.length;
  const avgLast = last4Weeks.reduce((a, b) => a + b, 0) / last4Weeks.length;

  return avgLast > avgFirst ? 'overload' : 'stagnated';
}

function ExerciseCard({ exercise }: { exercise: ExerciseData }) {
  const trend = getTrend(exercise.e1rm);
  const overloadStatus = getOverloadStatus(exercise.volume);

  // Current e1RM: last non-null value
  const currentE1rm = [...exercise.e1rm].reverse().find((v) => v != null);

  // Build sparkline data
  const sparkData = exercise.volume.map((v, i) => ({
    idx: i,
    volume: v,
  }));

  const trendConfig = {
    up: { color: '#22d37a', icon: <TrendingUp size={12} />, label: '↑' },
    down: { color: '#ff4d6a', icon: <TrendingDown size={12} />, label: '↓' },
    stable: { color: '#ffd166', icon: <Minus size={12} />, label: '→' },
  }[trend];

  const overloadColor = overloadStatus === 'overload' ? '#22d37a' : '#ffd166';

  return (
    <div
      className="rounded-lg p-3"
      style={{ background: 'var(--panel)', border: '1px solid var(--border)' }}
    >
      {/* Header */}
      <div className="flex items-start justify-between mb-1">
        <span
          className="text-xs font-medium truncate"
          style={{ color: 'var(--text)', maxWidth: '65%' }}
          title={exercise.exercise}
        >
          {exercise.exercise}
        </span>
        <div className="flex items-center gap-1" style={{ color: trendConfig.color }}>
          {trendConfig.icon}
        </div>
      </div>

      {/* Current e1RM */}
      <div className="flex items-baseline gap-1 mb-2">
        <span className="text-sm font-bold" style={{ color: 'var(--text)' }}>
          {currentE1rm != null ? `${currentE1rm.toFixed(0)}` : '—'}
        </span>
        <span className="text-[10px]" style={{ color: 'var(--sub)' }}>
          kg e1RM
        </span>
      </div>

      {/* Sparkline */}
      <div style={{ height: 60, width: '100%' }}>
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={sparkData}>
            <Line
              type="monotone"
              dataKey="volume"
              stroke="#4f9eff"
              strokeWidth={1.5}
              dot={false}
              connectNulls
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Overload badge */}
      <div className="mt-2 flex justify-center">
        <span
          className="text-[9px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full"
          style={{
            background: `${overloadColor}15`,
            color: overloadColor,
            border: `1px solid ${overloadColor}40`,
          }}
        >
          {overloadStatus === 'overload' ? 'Progressive Overload' : 'Stagnated'}
        </span>
      </div>
    </div>
  );
}

export default function ProgressiveOverloadTracker({
  exercises,
}: ProgressiveOverloadTrackerProps) {
  // Show top 5 exercises
  const top5 = exercises.slice(0, 5);

  return (
    <div
      className="rounded-xl p-4 border"
      style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
    >
      <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
        Progressive Overload Tracker
      </h3>
      {top5.length === 0 ? (
        <div className="text-xs text-center py-8" style={{ color: 'var(--sub)' }}>
          No exercise data available
        </div>
      ) : (
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: `repeat(${Math.min(top5.length, 3)}, 1fr)`,
            gap: '10px',
          }}
        >
          {top5.map((ex) => (
            <ExerciseCard key={ex.exercise} exercise={ex} />
          ))}
        </div>
      )}
    </div>
  );
}
