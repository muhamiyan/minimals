import {
  findFiscalPeriodCovering,
  type FiscalPeriodOption,
} from '@/shared/fiscal'

export function toIsoDate(value: Date): string {
  const year = value.getFullYear()
  const month = String(value.getMonth() + 1).padStart(2, '0')
  const day = String(value.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

export function todayIso(): string {
  return toIsoDate(new Date())
}

export function fiscalYearBounds(
  startMonth: number,
  now = new Date(),
): { start: string; end: string } {
  const month = startMonth >= 1 && startMonth <= 12 ? startMonth : 1
  const year =
    now.getMonth() + 1 >= month ? now.getFullYear() : now.getFullYear() - 1
  const start = new Date(year, month - 1, 1)
  const end = new Date(year, month - 1 + 12, 0)
  return { start: toIsoDate(start), end: toIsoDate(end) }
}

export function currentFiscalYearBounds(
  periods: FiscalPeriodOption[],
  now = new Date(),
): { start: string; end: string } {
  const covering = findFiscalPeriodCovering(toIsoDate(now), periods)
  if (covering) return { start: covering.startDate, end: covering.endDate }
  return fiscalYearBounds(1, now)
}

export function generalLedgerDefaults(): Record<string, any> {
  const today = new Date()
  const lastYear = new Date(today)
  lastYear.setFullYear(today.getFullYear() - 1)
  return {
    from_date: toIsoDate(lastYear),
    to_date: toIsoDate(today),
    account_id: '',
    ref_type: '',
    ref_name: '',
    group_by: 'none',
    include_cancelled: false,
    ascending: false,
  }
}

export function statementDefaults(
  periods: FiscalPeriodOption[] = [],
): Record<string, any> {
  const bounds = currentFiscalYearBounds(periods)
  return {
    based_on: 'until_date',
    periodicity: 'monthly',
    count: 3,
    to_date: todayIso(),
    from_year: Number(bounds.start.slice(0, 4)),
    to_year: Number(bounds.end.slice(0, 4)),
    consolidate_columns: false,
    hide_group_amounts: false,
  }
}

export function trialBalanceDefaults(
  periods: FiscalPeriodOption[] = [],
): Record<string, any> {
  const bounds = currentFiscalYearBounds(periods)
  return {
    from_date: bounds.start,
    to_date: bounds.end,
    hide_group_amounts: false,
  }
}
