import {
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  ResponsiveContainer,
  Tooltip,
} from 'recharts';

interface SegmentData {
  leftArm: number | null;
  rightArm: number | null;
  trunk: number | null;
  leftLeg: number | null;
  rightLeg: number | null;
}

interface MuscleGrowthRadarProps {
  current: SegmentData;
  baseline: SegmentData | null;
}

const SEGMENTS: Array<{ key: keyof SegmentData; label: string }> = [
  { key: 'leftArm', label: 'L Arm' },
  { key: 'rightArm', label: 'R Arm' },
  { key: 'trunk', label: 'Trunk' },
  { key: 'rightLeg', label: 'R Leg' },
  { key: 'leftLeg', label: 'L Leg' },
];

export default function MuscleGrowthRadar({
  current,
  baseline,
}: MuscleGrowthRadarProps) {
  const radarData = SEGMENTS.map(({ key, label }) => {
    const cur = current[key];
    const base = baseline?.[key] ?? null;
    const delta = cur != null && base != null ? cur - base : null;

    return {
      segment: label,
      current: cur ?? 0,
      baseline: base ?? 0,
      delta,
    };
  });

  // Compute max for domain
  const allValues = radarData.flatMap((d) => [d.current, d.baseline]).filter(Boolean);
  const maxVal = Math.max(...allValues, 1);

  return (
    <div
      className="rounded-xl p-4 border"
      style={{ background: 'var(--card)', borderColor: 'var(--border)' }}
    >
      <h3 className="text-sm font-semibold mb-3" style={{ color: 'var(--text)' }}>
        Muscle Mass by Segment
      </h3>
      <ResponsiveContainer width="100%" height={300}>
        <RadarChart data={radarData} cx="50%" cy="50%" outerRadius="70%">
          <PolarGrid stroke="var(--grid)" />
          <PolarAngleAxis
            dataKey="segment"
            tick={{ fill: 'var(--sub)', fontSize: 11 }}
          />
          <PolarRadiusAxis
            angle={90}
            domain={[0, Math.ceil(maxVal * 1.1)]}
            tick={{ fill: 'var(--sub)', fontSize: 9 }}
            stroke="var(--grid)"
          />
          <Tooltip
            contentStyle={{
              background: 'var(--card)',
              border: '1px solid var(--border)',
              borderRadius: 8,
              color: 'var(--text)',
              fontSize: 12,
            }}
            formatter={((value: unknown, name: unknown) => [
              `${Number(value).toFixed(1)} kg`,
              name === 'current' ? 'Current' : 'Baseline',
            ]) as never}
          />
          {/* Baseline radar - transparent/dashed */}
          {baseline && (
            <Radar
              name="baseline"
              dataKey="baseline"
              stroke="#6b7594"
              strokeWidth={1.5}
              strokeDasharray="4 3"
              fill="#6b7594"
              fillOpacity={0.05}
            />
          )}
          {/* Current radar - solid green fill */}
          <Radar
            name="current"
            dataKey="current"
            stroke="#22d37a"
            strokeWidth={2}
            fill="#22d37a"
            fillOpacity={0.2}
          />
        </RadarChart>
      </ResponsiveContainer>

      {/* Delta annotations */}
      {baseline && (
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(5, 1fr)',
            gap: '6px',
            marginTop: '8px',
          }}
        >
          {radarData.map((d) => (
            <div
              key={d.segment}
              className="text-center rounded-md py-1.5 px-1"
              style={{ background: 'var(--panel)', border: '1px solid var(--border)' }}
            >
              <div className="text-[10px]" style={{ color: 'var(--sub)' }}>
                {d.segment}
              </div>
              <div
                className="text-xs font-bold"
                style={{
                  color:
                    d.delta == null
                      ? 'var(--sub)'
                      : d.delta > 0
                        ? '#22d37a'
                        : d.delta < 0
                          ? '#ff4d6a'
                          : 'var(--sub)',
                }}
              >
                {d.delta != null
                  ? `${d.delta > 0 ? '+' : ''}${d.delta.toFixed(1)} kg`
                  : '—'}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
