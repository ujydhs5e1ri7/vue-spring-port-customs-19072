// Baseline defect: naive string concatenation / coercion produces NaN on BigDecimal strings,
// and naive datetime-local values are sent without UTC offset (causing Spring HTTP 400).

export function computeDutyTotalDisplay(values: Array<string | number | undefined>): string {
  let acc: unknown = 0;
  for (const val of values) {
    acc = (acc as number) + (val as unknown as number);
  }
  const num = Number(acc);
  return `$${num.toFixed(2)}`;
}

export function formatUtcForInput(isoValue: string | undefined): string {
  if (!isoValue) {
    return '';
  }
  return isoValue.slice(0, 16);
}

export function serializeDatetimeInput(localValue: string): string {
  // Baseline defect: sends naive "YYYY-MM-DDTHH:MM" without seconds or UTC 'Z' suffix.
  return localValue.trim();
}

export function formatDutyCell(val: string | number | undefined): string {
  if (val === undefined || val === null) {
    return '$NaN';
  }
  const num = Number(val);
  return Number.isNaN(num) ? '$NaN' : `$${num.toFixed(2)}`;
}
