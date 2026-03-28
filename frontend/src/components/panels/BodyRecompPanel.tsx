import { useMemo } from 'react';
import { useDashboard } from '../../context/DashboardContext';
import TimeSeriesChart from '../charts/TimeSeriesChart';
import GaugeChart from '../charts/GaugeChart';
import { C } from '../../utils/colors';
import { fmtNum, fmtDelta } from '../../utils/formatters';
import { calcFFMI, linearRegression, groupByWeek } from '../../utils/calculations';


const TARGET_BF_PCT = 12;
const HEIGHT_M = 1.78;

export default function BodyRecompPanel() {
  const { state } = useDashboard();
  const metrics = state.metrics ?? [];

  // --- Trajectory chart data ---
  const trajectoryData = useMemo(
    () =>
      metrics.map((r) => ({
        date: r.date,
        lean_mass_kg: r.lean_mass_kg,
        lean_mass_kg_7d: r.lean_mass_kg_7d,
        body_fat_display: r.body_fat_pct != null ? (r.body_fat_pct as number) * 100 : null,
        body_fat_7d_display: r.body_fat_pct_7d != null ? (r.body_fat_pct_7d as number) * 100 : null,
      })),
    [metrics],
  );

  // --- Weekly recomp table ---
  const weeklyRows = useMemo(() => {
    const weeks = groupByWeek(metrics);
    return weeks.map(({ week, records }) => {
      const first = records[0];
      const last = records[records.length - 1];
      const weightDelta =
        first.weight_kg != null && last.weight_kg != null
          ? (last.weight_kg as number) - (first.weight_kg as number)
          : 0;
      const leanDelta =
        first.lean_mass_kg != null && last.lean_mass_kg != null
          ? (last.lean_mass_kg as number) - (first.lean_mass_kg as number)
          : 0;
      const fatDelta = weightDelta - leanDelta;
      const totalVolume = records.reduce(
        (s, r) => s + ((r.active_cal as number) ?? 0),
        0,
      );

      let rowColor = 'text-yellow-400';
      if (leanDelta > 0.01 && fatDelta < -0.01) rowColor = 'text-green-400';
      else if (leanDelta < -0.01 && fatDelta > 0.01) rowColor = 'text-red-400';

      return { weekLabel: week, weightDelta, leanDelta, fatDelta, totalVolume, rowColor };
    });
  }, [metrics]);

  // --- FFMI ---
  const latestLean = useMemo(() => {
    for (let i = metrics.length - 1; i >= 0; i--) {
      if (metrics[i].lean_mass_kg != null) return metrics[i].lean_mass_kg as number;
    }
    return null;
  }, [metrics]);

  const ffmi = latestLean != null ? calcFFMI(latestLean, HEIGHT_M) : null;

  // --- Goal projection ---
  const projection = useMemo(() => {
    const bfPoints = metrics
      .filter((r) => r.body_fat_pct != null)
      .map((r, i) => ({ x: i, y: (r.body_fat_pct as number) * 100 }));
    const leanPoints = metrics
      .filter((r) => r.lean_mass_kg != null)
      .map((r, i) => ({ x: i, y: r.lean_mass_kg as number }));

    const currentBf = bfPoints.length > 0 ? bfPoints[bfPoints.length - 1].y : null;
    const currentLean = leanPoints.length > 0 ? leanPoints[leanPoints.length - 1].y : null;

    let bfTrend: 'down' | 'up' | 'flat' = 'flat';
    let leanTrend: 'down' | 'up' | 'flat' = 'flat';
    let bfRatePerWeek = 0;
    let leanRatePerWeek = 0;
    let targetDate: string | null = null;

    if (bfPoints.length >= 14) {
      const reg = linearRegression(bfPoints);
      bfTrend = reg.slope < -0.001 ? 'down' : reg.slope > 0.001 ? 'up' : 'flat';
      bfRatePerWeek = reg.slope * 7;
      if (currentBf != null && currentBf > TARGET_BF_PCT && bfTrend === 'down') {
        const daysToTarget = (TARGET_BF_PCT - reg.intercept) / reg.slope - bfPoints[bfPoints.length - 1].x;
        if (daysToTarget > 0 && daysToTarget < 365 * 3) {
          const lastDateStr = metrics.filter((r) => r.body_fat_pct != null).pop()?.date;
          if (lastDateStr) {
            const d = new Date(lastDateStr + 'T00:00:00');
            d.setDate(d.getDate() + Math.round(daysToTarget));
            targetDate = d.toLocaleDateString('pt-BR', { month: 'short', year: 'numeric' });
          }
        }
      }
    }

    if (leanPoints.length >= 14) {
      const reg = linearRegression(leanPoints);
      leanTrend = reg.slope < -0.001 ? 'down' : reg.slope > 0.001 ? 'up' : 'flat';
      leanRatePerWeek = reg.slope * 7;
    }

    return { currentBf, currentLean, bfTrend, leanTrend, bfRatePerWeek, leanRatePerWeek, targetDate };
  }, [metrics]);

  // --- Caloric balance estimator ---
  const caloricEstimate = useMemo(() => {
    const weightPoints = metrics.filter((r) => r.weight_kg != null);
    if (weightPoints.length < 14) return null;

    const recent = weightPoints.slice(-14);
    const first = recent[0].weight_kg as number;
    const last = recent[recent.length - 1].weight_kg as number;
    const weeks = recent.length / 7;
    const deltaPerWeek = (last - first) / weeks;
    const kcalPerDay = (deltaPerWeek * 7700) / 7;

    return { deltaPerWeek, kcalPerDay };
  }, [metrics]);

  const trendArrow = (t: 'up' | 'down' | 'flat') =>
    t === 'up' ? '\u2191' : t === 'down' ? '\u2193' : '\u2192';

  return (
    <div className="space-y-6">
      {/* Trajectory — full width */}
      <TimeSeriesChart
        title="Recomp Trajectory"
        data={trajectoryData}
        lines={[
          { key: 'lean_mass_kg', color: C.green, name: 'Lean Mass (kg)', yAxisId: 'left' },
          { key: 'lean_mass_kg_7d', color: C.green, name: 'Lean Mass 7d', yAxisId: 'left', strokeDasharray: '5 5' },
          { key: 'body_fat_display', color: C.red, name: 'Body Fat %', yAxisId: 'right' },
          { key: 'body_fat_7d_display', color: C.red, name: 'Body Fat 7d %', yAxisId: 'right', strokeDasharray: '5 5' },
        ]}
        referenceLines={[{ y: TARGET_BF_PCT, color: C.accent, label: `${TARGET_BF_PCT}% target` }]}
        showRightAxis
        height={350}
      />

      {/* Weekly Recomp Summary Table */}
      <div className="w-full rounded-xl border border-[#272B42] bg-[#1A1D2E] p-6 overflow-x-auto">
        <h3 className="text-base font-semibold text-[#E8EDF8] mb-4">Weekly Recomp Summary</h3>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-[#6B7594] border-b border-[#272B42]">
              <th className="text-left py-2 px-3">Week</th>
              <th className="text-right py-2 px-3">Weight &Delta;</th>
              <th className="text-right py-2 px-3">Lean Mass &Delta;</th>
              <th className="text-right py-2 px-3">Fat Mass &Delta;</th>
              <th className="text-right py-2 px-3">Active Cal</th>
            </tr>
          </thead>
          <tbody>
            {weeklyRows.slice(-12).map((row) => (
              <tr key={row.weekLabel} className={`${row.rowColor} border-b border-[#272B42]/50`}>
                <td className="py-2 px-3">{row.weekLabel}</td>
                <td className="text-right py-2 px-3">{fmtDelta(row.weightDelta)} kg</td>
                <td className="text-right py-2 px-3">{fmtDelta(row.leanDelta)} kg</td>
                <td className="text-right py-2 px-3">{fmtDelta(row.fatDelta)} kg</td>
                <td className="text-right py-2 px-3">{fmtNum(row.totalVolume, 0)}</td>
              </tr>
            ))}
            {weeklyRows.length === 0 && (
              <tr>
                <td colSpan={5} className="text-center py-4 text-[#6B7594]">
                  No weekly data available
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* FFMI Gauge, Goal Projection, Caloric Balance */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <GaugeChart
          title="FFMI"
          value={ffmi ?? 0}
          min={14}
          max={28}
          unit=""
          zones={[
            { from: 14, to: 18, color: C.red, label: 'Below Avg' },
            { from: 18, to: 20, color: C.orange, label: 'Average' },
            { from: 20, to: 22, color: C.yellow, label: 'Above Avg' },
            { from: 22, to: 25, color: C.green, label: 'Athletic' },
            { from: 25, to: 28, color: C.accent, label: 'Elite' },
          ]}
        />

        {/* Goal Projection */}
        <div className="rounded-xl border border-[#272B42] bg-[#1A1D2E] p-6 flex flex-col justify-center">
          <h3 className="text-base font-semibold text-[#E8EDF8] mb-4">Goal Projection</h3>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between">
              <span className="text-[#6B7594]">Body Fat %</span>
              <span>
                {projection.currentBf != null ? fmtNum(projection.currentBf) + '%' : '\u2014'}{' '}
                <span className={projection.bfTrend === 'down' ? 'text-green-400' : projection.bfTrend === 'up' ? 'text-red-400' : 'text-[#6B7594]'}>
                  {trendArrow(projection.bfTrend)}
                </span>
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-[#6B7594]">BF Rate / week</span>
              <span>{fmtDelta(projection.bfRatePerWeek)} pp</span>
            </div>
            <div className="flex justify-between">
              <span className="text-[#6B7594]">Est. {TARGET_BF_PCT}% by</span>
              <span>{projection.targetDate ?? '\u2014'}</span>
            </div>
            <hr className="border-[#272B42]" />
            <div className="flex justify-between">
              <span className="text-[#6B7594]">Lean Mass</span>
              <span>
                {projection.currentLean != null ? fmtNum(projection.currentLean) + ' kg' : '\u2014'}{' '}
                <span className={projection.leanTrend === 'up' ? 'text-green-400' : projection.leanTrend === 'down' ? 'text-red-400' : 'text-[#6B7594]'}>
                  {trendArrow(projection.leanTrend)}
                </span>
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-[#6B7594]">Lean Rate / week</span>
              <span>{fmtDelta(projection.leanRatePerWeek)} kg</span>
            </div>
          </div>
        </div>

        {/* Caloric Balance Estimator */}
        <div className="rounded-xl border border-[#272B42] bg-[#1A1D2E] p-6 flex flex-col justify-center">
          <h3 className="text-base font-semibold text-[#E8EDF8] mb-4">Caloric Balance Est.</h3>
          {caloricEstimate ? (
            <div className="space-y-3 text-sm">
              <div className="flex justify-between">
                <span className="text-[#6B7594]">Weight &Delta; / week</span>
                <span>{fmtDelta(caloricEstimate.deltaPerWeek)} kg</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#6B7594]">Est. daily balance</span>
                <span className={caloricEstimate.kcalPerDay > 0 ? 'text-orange-400' : 'text-green-400'}>
                  {fmtDelta(Math.round(caloricEstimate.kcalPerDay))} kcal
                </span>
              </div>
              <hr className="border-[#272B42]" />
              <p className="text-xs text-[#6B7594]">
                {caloricEstimate.kcalPerDay > 100
                  ? 'Surplus detected \u2014 supports muscle gain if paired with training.'
                  : caloricEstimate.kcalPerDay < -100
                    ? 'Deficit detected \u2014 supports fat loss. Monitor lean mass retention.'
                    : 'Near maintenance \u2014 body recomposition territory.'}
              </p>
            </div>
          ) : (
            <p className="text-sm text-[#6B7594]">Need 14+ days of weight data</p>
          )}
        </div>
      </div>
    </div>
  );
}
