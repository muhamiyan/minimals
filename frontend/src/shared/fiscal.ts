export interface FiscalPeriodOption {
  id: string
  name: string
  startDate: string
  endDate: string
  status: 'OPEN' | 'CLOSED'
}

export interface FiscalSettings {
  fiscalYearRequired: boolean
  fiscalYearStartMonth: number
  items: FiscalPeriodOption[]
}

export function fiscalPeriodCovers(
  period: FiscalPeriodOption,
  value: string,
): boolean {
  if (!value) return false
  return period.startDate <= value && period.endDate >= value
}

export function findFiscalPeriodCovering(
  value: string,
  periods: FiscalPeriodOption[],
): FiscalPeriodOption | null {
  if (!value) return null
  return periods.find((period) => fiscalPeriodCovers(period, value)) ?? null
}
