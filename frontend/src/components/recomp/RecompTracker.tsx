import { ArrowUp, ArrowDown } from 'lucide-react';

interface RecompTrackerProps {
  score: number;
  isRecomposition: boolean;
  leanMassDelta: number;
  bodyFatDelta: number;
  weightDelta: number;
  leanMassRatio: number;
}

export default function RecompTracker({
  score,
  isRecomposition,
  leanMassDelta,
  bodyFatDelta,
  weightDelta,
  leanMassRatio,
}: RecompTrackerProps) {
  const clampedScore = Math.max(0, Math.min(100, score));
  const scoreColor = clampedScore > 70 ? '#22d37a' : clampedScore > 40 ? '#ffd166' : '#ff4d6a';

  // SVG circle gauge parameters
  const size = 160;
  const strokeWidth = 12;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clampedScore / 100) * circumference;

  const deltas: Array<{
    label: string;
    value: number;
    unit: string;
    invertDelta: boolean;
  }> = [
    { label: 'Weight', value: weightDelta, unit: 'kg', invertDelta: true },
    { label: 'Lean Mass', value: leanMassDelta, unit: 'kg', invertDelta: false },
    { label: 'Body Fat', value: bodyFatDelta, unit: '%', invertDelta: true },
    { label: 'Lean Ratio', value: leanMassRatio, unit: '', invertDelta: false },
  ];

  return (
    <div
      className="rounded-xl p-4 border"
      style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
    >
      <div className="flex items-center gap-2 mb-3">
        <h3 className="text-sm font-semibold" style={{ color: 'var(--text)' }}>
          Recomposition Score
        </h3>
        {isRecomposition && (
          <span
            className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full"
            style={{
              background: '#22d37a18',
              color: '#22d37a',
              border: '1px solid #22d37a40',
            }}
          >
            Recomposing
          </span>
        )}
        {!isRecomposition && (
          <span
            className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full"
            style={{
              background: '#ff4d6a18',
              color: '#ff4d6a',
              border: '1px solid #ff4d6a40',
            }}
          >
            Not Recomposing
          </span>
        )}
      </div>

      {/* Circular Gauge */}
      <div className="flex justify-center mb-4">
        <div style={{ position: 'relative', width: size, height: size }}>
          <svg width={size} height={size}>
            {/* Background circle */}
            <circle
              cx={size / 2}
              cy={size / 2}
              r={radius}
              fill="none"
              stroke="var(--border)"
              strokeWidth={strokeWidth}
            />
            {/* Score arc */}
            <circle
              cx={size / 2}
              cy={size / 2}
              r={radius}
              fill="none"
              stroke={scoreColor}
              strokeWidth={strokeWidth}
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={offset}
              style={{
                transform: 'rotate(-90deg)',
                transformOrigin: '50% 50%',
                transition: 'stroke-dashoffset 0.8s ease-out, stroke 0.4s ease',
              }}
            />
          </svg>
          {/* Center text */}
          <div
            style={{
              position: 'absolute',
              top: 0,
              left: 0,
              width: '100%',
              height: '100%',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <span
              className="text-3xl font-bold"
              style={{ color: scoreColor, lineHeight: 1 }}
            >
              {Math.round(clampedScore)}
            </span>
            <span className="text-[10px] mt-1" style={{ color: 'var(--sub)' }}>
              / 100
            </span>
          </div>
        </div>
      </div>

      {/* Delta Cards */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(4, 1fr)',
          gap: '8px',
        }}
      >
        {deltas.map((d) => {
          const isPositive = d.value > 0;
          const isNegative = d.value < 0;
          const isGood = d.invertDelta ? isNegative : isPositive;
          const isBad = d.invertDelta ? isPositive : isNegative;
          const arrowColor = isGood ? '#22d37a' : isBad ? '#ff4d6a' : 'var(--sub)';

          return (
            <div
              key={d.label}
              className="rounded-lg p-2.5 text-center"
              style={{
                background: 'var(--panel)',
                border: '1px solid var(--border)',
              }}
            >
              <span
                className="text-[10px] block mb-1"
                style={{ color: 'var(--sub)' }}
              >
                {d.label}
              </span>
              <div className="flex items-center justify-center gap-1">
                {d.value !== 0 && (
                  isPositive ? (
                    <ArrowUp size={12} style={{ color: arrowColor }} />
                  ) : (
                    <ArrowDown size={12} style={{ color: arrowColor }} />
                  )
                )}
                <span
                  className="text-sm font-bold"
                  style={{ color: arrowColor }}
                >
                  {d.label === 'Lean Ratio'
                    ? d.value.toFixed(2)
                    : `${Math.abs(d.value).toFixed(1)}`}
                </span>
                {d.unit && (
                  <span className="text-[10px]" style={{ color: 'var(--sub)' }}>
                    {d.unit}
                  </span>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
