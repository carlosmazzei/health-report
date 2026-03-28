interface MetricCardProps {
  title: string;
  value: string;
  delta?: number;
  unit?: string;
  color?: string;
}

export default function MetricCard({
  title,
  value,
  delta,
  unit,
  color = '#4F9EFF',
}: MetricCardProps) {
  const isPositive = delta !== undefined && delta >= 0;

  return (
    <div className="flex w-[180px] flex-col gap-1 rounded-lg border border-[#272B42] bg-[#1A1D2E] p-4">
      <span className="text-xs font-medium uppercase tracking-wider text-[#6B7594]">
        {title}
      </span>
      <div className="flex items-baseline gap-1">
        <span className="text-2xl font-bold" style={{ color }}>
          {value}
        </span>
        {unit && (
          <span className="text-sm text-[#6B7594]">{unit}</span>
        )}
      </div>
      {delta !== undefined && (
        <div
          className={`flex items-center gap-1 text-xs font-medium ${
            isPositive ? 'text-[#22D37A]' : 'text-red-400'
          }`}
        >
          <svg
            className={`h-3 w-3 ${isPositive ? '' : 'rotate-180'}`}
            fill="currentColor"
            viewBox="0 0 20 20"
          >
            <path
              fillRule="evenodd"
              d="M5.293 9.707a1 1 0 010-1.414l4-4a1 1 0 011.414 0l4 4a1 1 0 01-1.414 1.414L11 7.414V15a1 1 0 11-2 0V7.414L6.707 9.707a1 1 0 01-1.414 0z"
              clipRule="evenodd"
            />
          </svg>
          <span>{Math.abs(delta).toFixed(1)}%</span>
        </div>
      )}
    </div>
  );
}
