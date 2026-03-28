import { useMemo } from 'react';

interface WorkoutEntry {
  date: string;
  workout_type: string | null;
  duration_min: number | null;
  calories: number | null;
}

interface Props {
  workouts: WorkoutEntry[];
}

const DAY_LABELS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

function getISODayOfWeek(dateStr: string): number {
  // 0=Mon ... 6=Sun
  const d = new Date(dateStr + 'T00:00:00');
  return (d.getDay() + 6) % 7;
}

function addDays(dateStr: string, days: number): string {
  const d = new Date(dateStr + 'T00:00:00');
  d.setDate(d.getDate() + days);
  return d.toISOString().slice(0, 10);
}

function formatMonth(dateStr: string): string {
  const d = new Date(dateStr + 'T00:00:00');
  return d.toLocaleDateString('en-US', { month: 'short' });
}

function intensityColor(calories: number, maxCal: number): string {
  if (maxCal === 0) return 'rgba(34,211,122,0.4)';
  const t = Math.min(calories / maxCal, 1);
  const alpha = 0.2 + t * 0.8;
  return `rgba(34, 211, 122, ${alpha})`;
}

export default function WorkoutCalendar({ workouts }: Props) {
  const { grid, monthLabels, maxCal } = useMemo(() => {
    // Group workouts by date
    const byDate = new Map<string, { totalCal: number; totalDur: number; types: string[] }>();
    for (const w of workouts) {
      const existing = byDate.get(w.date);
      if (existing) {
        existing.totalCal += w.calories ?? 0;
        existing.totalDur += w.duration_min ?? 0;
        if (w.workout_type) existing.types.push(w.workout_type);
      } else {
        byDate.set(w.date, {
          totalCal: w.calories ?? 0,
          totalDur: w.duration_min ?? 0,
          types: w.workout_type ? [w.workout_type] : [],
        });
      }
    }

    if (byDate.size === 0) {
      return { grid: [], monthLabels: [], maxCal: 0 };
    }

    // Determine date range
    const allDates = Array.from(byDate.keys()).sort();
    const startDate = allDates[0];
    const endDate = allDates[allDates.length - 1];

    // Align start to Monday
    const startDow = getISODayOfWeek(startDate);
    const alignedStart = addDays(startDate, -startDow);

    // Build grid cells
    const cells: Array<{
      date: string;
      dow: number;
      week: number;
      hasWorkout: boolean;
      calories: number;
      duration: number;
      types: string[];
    }> = [];

    let mCal = 0;
    let current = alignedStart;
    let week = 0;

    while (current <= endDate) {
      const dow = getISODayOfWeek(current);
      const entry = byDate.get(current);
      const cal = entry?.totalCal ?? 0;
      if (cal > mCal) mCal = cal;

      cells.push({
        date: current,
        dow,
        week,
        hasWorkout: !!entry,
        calories: cal,
        duration: entry?.totalDur ?? 0,
        types: entry?.types ?? [],
      });

      if (dow === 6) week++;
      current = addDays(current, 1);
    }

    // Month labels – find the first occurrence of each month in the grid
    const months: Array<{ label: string; week: number }> = [];
    let lastMonth = '';
    for (const cell of cells) {
      if (cell.dow === 0) {
        const m = formatMonth(cell.date);
        if (m !== lastMonth) {
          months.push({ label: m, week: cell.week });
          lastMonth = m;
        }
      }
    }

    return { grid: cells, monthLabels: months, maxCal: mCal };
  }, [workouts]);

  const totalWeeks = grid.length > 0 ? grid[grid.length - 1].week + 1 : 0;
  const cellSize = 14;
  const gap = 2;

  if (grid.length === 0) {
    return (
      <div
        className="rounded-xl p-4 border"
        style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
      >
        <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
          Workout Calendar
        </h3>
        <p className="text-xs" style={{ color: 'var(--sub)' }}>
          No workout data available.
        </p>
      </div>
    );
  }

  return (
    <div
      className="rounded-xl p-4 border"
      style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
    >
      <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
        Workout Calendar
      </h3>

      <div className="overflow-x-auto">
        <div style={{ display: 'flex', gap: 4 }}>
          {/* Day labels column */}
          <div
            style={{
              display: 'grid',
              gridTemplateRows: `20px repeat(7, ${cellSize}px)`,
              gap,
              flexShrink: 0,
            }}
          >
            <div /> {/* spacer for month row */}
            {DAY_LABELS.map((label, i) => (
              <div
                key={i}
                className="flex items-center"
                style={{
                  fontSize: 9,
                  color: 'var(--sub)',
                  height: cellSize,
                  lineHeight: `${cellSize}px`,
                }}
              >
                {i % 2 === 0 ? label : ''}
              </div>
            ))}
          </div>

          {/* Calendar grid */}
          <div style={{ position: 'relative' }}>
            {/* Month labels */}
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: `repeat(${totalWeeks}, ${cellSize}px)`,
                gap,
                height: 20,
                marginBottom: gap,
              }}
            >
              {monthLabels.map((m, i) => (
                <div
                  key={i}
                  className="flex items-end"
                  style={{
                    gridColumnStart: m.week + 1,
                    fontSize: 9,
                    color: 'var(--sub)',
                    whiteSpace: 'nowrap',
                  }}
                >
                  {m.label}
                </div>
              ))}
            </div>

            {/* Cells grid */}
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: `repeat(${totalWeeks}, ${cellSize}px)`,
                gridTemplateRows: `repeat(7, ${cellSize}px)`,
                gap,
              }}
            >
              {grid.map((cell) => (
                <div
                  key={cell.date}
                  style={{
                    gridColumn: cell.week + 1,
                    gridRow: cell.dow + 1,
                    width: cellSize,
                    height: cellSize,
                    borderRadius: 2,
                    background: cell.hasWorkout
                      ? intensityColor(cell.calories, maxCal)
                      : 'rgba(255,255,255,0.04)',
                    cursor: 'default',
                  }}
                  title={
                    cell.hasWorkout
                      ? `${cell.date}\n${cell.types.join(', ')}\n${cell.calories} cal · ${cell.duration} min`
                      : `${cell.date} — Rest day`
                  }
                />
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Legend */}
      <div className="flex items-center gap-2 mt-3">
        <span className="text-[10px]" style={{ color: 'var(--sub)' }}>Less</span>
        {[0.1, 0.3, 0.5, 0.7, 1.0].map((t) => (
          <div
            key={t}
            style={{
              width: 10,
              height: 10,
              borderRadius: 2,
              background: `rgba(34, 211, 122, ${0.2 + t * 0.8})`,
            }}
          />
        ))}
        <span className="text-[10px]" style={{ color: 'var(--sub)' }}>More</span>
      </div>
    </div>
  );
}
