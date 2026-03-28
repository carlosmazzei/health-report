/** Derived metric calculations for the dashboard. */

import type { DailyRecord } from '../types/metrics';

/**
 * Fat-Free Mass Index (FFMI).
 * FFMI = lean_mass_kg / height_m² + 6.1 × (1.8 - height_m)
 * Normal: 18-20, Athletic: 20-23, Elite: 23-25, Exceptional: 25+
 */
export function calcFFMI(leanMassKg: number, heightM: number): number {
  return leanMassKg / (heightM * heightM) + 6.1 * (1.8 - heightM);
}

/**
 * Simple linear regression — returns slope and r².
 */
export function linearRegression(
  data: { x: number; y: number }[]
): { slope: number; intercept: number; r2: number } {
  const n = data.length;
  if (n < 2) return { slope: 0, intercept: 0, r2: 0 };

  const sumX = data.reduce((s, d) => s + d.x, 0);
  const sumY = data.reduce((s, d) => s + d.y, 0);
  const sumXY = data.reduce((s, d) => s + d.x * d.y, 0);
  const sumX2 = data.reduce((s, d) => s + d.x * d.x, 0);

  const denom = n * sumX2 - sumX * sumX;
  if (denom === 0) return { slope: 0, intercept: sumY / n, r2: 0 };

  const slope = (n * sumXY - sumX * sumY) / denom;
  const intercept = (sumY - slope * sumX) / n;

  const ssRes = data.reduce((s, d) => s + (d.y - (slope * d.x + intercept)) ** 2, 0);
  const ssTot = data.reduce((s, d) => s + (d.y - sumY / n) ** 2, 0);
  const r2 = ssTot === 0 ? 0 : 1 - ssRes / ssTot;

  return { slope, intercept, r2 };
}

/**
 * Project when a target metric value will be reached based on linear trend.
 */
export function projectTargetDate(
  data: DailyRecord[],
  metric: string,
  targetValue: number,
): Date | null {
  const points = data
    .filter((d) => d[metric] != null)
    .map((d, i) => ({ x: i, y: d[metric] as number, date: d.date }));

  if (points.length < 14) return null;

  const reg = linearRegression(points);
  if (reg.slope === 0) return null;

  const daysToTarget = (targetValue - reg.intercept) / reg.slope - points[points.length - 1].x;
  if (daysToTarget < 0 || daysToTarget > 365 * 3) return null;

  const lastDate = new Date(points[points.length - 1].date + 'T00:00:00');
  lastDate.setDate(lastDate.getDate() + Math.round(daysToTarget));
  return lastDate;
}

/**
 * Group daily records into weekly buckets.
 */
export function groupByWeek(data: DailyRecord[]): { week: string; records: DailyRecord[] }[] {
  const weeks: Map<string, DailyRecord[]> = new Map();

  for (const record of data) {
    const d = new Date(record.date + 'T00:00:00');
    const monday = new Date(d);
    monday.setDate(d.getDate() - ((d.getDay() + 6) % 7));
    const key = monday.toISOString().split('T')[0];
    if (!weeks.has(key)) weeks.set(key, []);
    weeks.get(key)!.push(record);
  }

  return Array.from(weeks.entries())
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([week, records]) => ({ week, records }));
}
