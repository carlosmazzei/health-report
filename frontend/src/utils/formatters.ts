/** Formatting helpers for metric display. */

export function fmtNum(val: number | null | undefined, decimals = 1): string {
  if (val == null) return '—';
  return val.toFixed(decimals);
}

export function fmtPct(val: number | null | undefined, decimals = 1): string {
  if (val == null) return '—';
  return `${val.toFixed(decimals)}%`;
}

export function fmtDelta(val: number | null | undefined, decimals = 1): string {
  if (val == null) return '—';
  const sign = val > 0 ? '+' : '';
  return `${sign}${val.toFixed(decimals)}`;
}

export function fmtDate(dateStr: string): string {
  const d = new Date(dateStr + 'T00:00:00');
  return d.toLocaleDateString('pt-BR', { day: '2-digit', month: 'short' });
}

export function fmtMinToHours(min: number | null | undefined): string {
  if (min == null) return '—';
  const h = Math.floor(min / 60);
  const m = Math.round(min % 60);
  return `${h}h${m.toString().padStart(2, '0')}`;
}
