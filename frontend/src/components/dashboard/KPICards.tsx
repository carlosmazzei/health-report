import { ArrowUp, ArrowDown, Weight, Heart, Activity, Moon, Footprints, Flame, Wind, Brain } from 'lucide-react';

interface KPICardsProps {
  weight?: number;
  bodyFat?: number;
  leanMass?: number;
  vo2max?: number;
  rhr?: number;
  hrv?: number;
  sleepHours?: number;
  steps?: number;
  deltas?: {
    weight?: number;
    bodyFat?: number;
    leanMass?: number;
    vo2max?: number;
    rhr?: number;
    hrv?: number;
    sleepHours?: number;
    steps?: number;
  };
}

interface MetricCard {
  label: string;
  value: number | undefined;
  unit: string;
  color: string;
  icon: React.ReactNode;
  delta?: number;
  invertDelta?: boolean;
}

export default function KPICards({ weight, bodyFat, leanMass, vo2max, rhr, hrv, sleepHours, steps, deltas = {} }: KPICardsProps) {
  const metrics: MetricCard[] = [
    { label: 'Weight', value: weight, unit: 'kg', color: '#4f9eff', icon: <Weight size={16} />, delta: deltas.weight, invertDelta: true },
    { label: 'Body Fat', value: bodyFat, unit: '%', color: '#ff4d6a', icon: <Flame size={16} />, delta: deltas.bodyFat, invertDelta: true },
    { label: 'Lean Mass', value: leanMass, unit: 'kg', color: '#22d37a', icon: <Activity size={16} />, delta: deltas.leanMass },
    { label: 'VO₂ Max', value: vo2max, unit: 'ml/kg', color: '#1fcecb', icon: <Wind size={16} />, delta: deltas.vo2max },
    { label: 'Resting HR', value: rhr, unit: 'bpm', color: '#ff4d6a', icon: <Heart size={16} />, delta: deltas.rhr, invertDelta: true },
    { label: 'HRV', value: hrv, unit: 'ms', color: '#22d37a', icon: <Brain size={16} />, delta: deltas.hrv },
    { label: 'Sleep', value: sleepHours, unit: 'hrs', color: '#9b7fea', icon: <Moon size={16} />, delta: deltas.sleepHours },
    { label: 'Steps', value: steps, unit: '', color: '#ff8c42', icon: <Footprints size={16} />, delta: deltas.steps },
  ];

  const formatValue = (val: number | undefined, unit: string): string => {
    if (val == null) return '—';
    if (unit === '' && val >= 1000) return `${(val / 1000).toFixed(1)}k`;
    if (unit === 'hrs') return val.toFixed(1);
    if (unit === '%') return val.toFixed(1);
    if (unit === 'ml/kg') return val.toFixed(1);
    if (unit === 'bpm' || unit === 'ms') return Math.round(val).toString();
    return val.toFixed(1);
  };

  return (
    <div
      className="rounded-xl p-4 border"
      style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
    >
      <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
        Key Metrics
      </h3>
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(4, 1fr)',
          gap: '12px',
        }}
      >
        {metrics.map((m) => {
          const deltaVal = m.delta;
          const isPositive = deltaVal != null && deltaVal > 0;
          const isNegative = deltaVal != null && deltaVal < 0;
          // For inverted metrics (like weight, body fat, RHR), decrease is good
          const goodDirection = m.invertDelta
            ? isNegative
            : isPositive;
          const badDirection = m.invertDelta
            ? isPositive
            : isNegative;

          return (
            <div
              key={m.label}
              className="rounded-lg p-3"
              style={{ background: 'var(--panel)', border: '1px solid var(--border)' }}
            >
              <div className="flex items-center gap-2 mb-2">
                <div
                  className="flex items-center justify-center rounded-md"
                  style={{
                    width: 28,
                    height: 28,
                    background: `${m.color}18`,
                    color: m.color,
                  }}
                >
                  {m.icon}
                </div>
                <span className="text-xs" style={{ color: 'var(--sub)' }}>
                  {m.label}
                </span>
              </div>
              <div className="flex items-end gap-1.5">
                <span className="text-lg font-bold" style={{ color: 'var(--text)' }}>
                  {formatValue(m.value, m.unit)}
                </span>
                {m.unit && (
                  <span className="text-xs mb-0.5" style={{ color: 'var(--sub)' }}>
                    {m.unit}
                  </span>
                )}
              </div>
              {deltaVal != null && deltaVal !== 0 && (
                <div className="flex items-center gap-1 mt-1">
                  {isPositive ? (
                    <ArrowUp size={12} style={{ color: goodDirection ? '#22d37a' : '#ff4d6a' }} />
                  ) : (
                    <ArrowDown size={12} style={{ color: badDirection ? '#ff4d6a' : '#22d37a' }} />
                  )}
                  <span
                    className="text-xs font-medium"
                    style={{
                      color: goodDirection ? '#22d37a' : badDirection ? '#ff4d6a' : 'var(--sub)',
                    }}
                  >
                    {Math.abs(deltaVal).toFixed(1)}
                  </span>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
