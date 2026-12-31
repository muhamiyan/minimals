import { computed, ref } from 'vue'

import { i18n, timeFormat } from '@/app/i18n'

export interface MoneyConfig {
  currencyCode: string
  fractionDigits: number
  roundingMode: string
}

export const DATE_FORMATS = [
  'dd-mm-yyyy',
  'dd/mm/yyyy',
  'dd.mm.yyyy',
  'mm-dd-yyyy',
  'mm/dd/yyyy',
  'yyyy-mm-dd',
  'dd MMM yyyy',
] as const

export type DateFormat = (typeof DATE_FORMATS)[number]

const DEFAULT_DATE_FORMAT: DateFormat = 'dd-mm-yyyy'

declare global {
  interface Window {
    moneyConfig?: MoneyConfig
    dateFormat?: string
  }
}

const DEFAULT_MONEY_CONFIG: MoneyConfig = {
  currencyCode: 'IDR',
  fractionDigits: 2,
  roundingMode: 'HALF_UP',
}

const INTL_ROUNDING_MODE: Record<string, string> = {
  HALF_UP: 'halfExpand',
  HALF_EVEN: 'halfEven',
  HALF_DOWN: 'halfTrunc',
  DOWN: 'trunc',
  UP: 'expand',
  FLOOR: 'floor',
  CEILING: 'ceil',
}

function validCurrencyCode(value: string | undefined): string | null {
  const code = (value ?? '').trim().toUpperCase()
  return /^[A-Z]{3}$/.test(code) ? code : null
}

function validFractionDigits(value: number | undefined): number | null {
  return typeof value === 'number' &&
    Number.isInteger(value) &&
    value >= 0 &&
    value <= 2
    ? value
    : null
}

function validRoundingMode(value: string | undefined): string | null {
  const mode = (value ?? '').trim().toUpperCase()
  return mode in INTL_ROUNDING_MODE ? mode : null
}

const moneyConfig: MoneyConfig = {
  currencyCode:
    validCurrencyCode(window.moneyConfig?.currencyCode) ??
    DEFAULT_MONEY_CONFIG.currencyCode,
  fractionDigits:
    validFractionDigits(window.moneyConfig?.fractionDigits) ??
    DEFAULT_MONEY_CONFIG.fractionDigits,
  roundingMode:
    validRoundingMode(window.moneyConfig?.roundingMode) ??
    DEFAULT_MONEY_CONFIG.roundingMode,
}

export function applyMoneyConfig(patch: Partial<MoneyConfig>): void {
  const currency = validCurrencyCode(patch.currencyCode)
  if (currency) moneyConfig.currencyCode = currency
  const digits = validFractionDigits(patch.fractionDigits)
  if (digits !== null) moneyConfig.fractionDigits = digits
  const mode = validRoundingMode(patch.roundingMode)
  if (mode) moneyConfig.roundingMode = mode
}

export function getMoneyFractionDigits(): number {
  return moneyConfig.fractionDigits
}

export function quantizeToWholeUnit(value: number): number {
  if (!Number.isFinite(value) || value === 0) return 0
  const mode = moneyConfig.roundingMode
  if (mode === 'FLOOR') return Math.floor(value)
  if (mode === 'CEILING') return Math.ceil(value)
  const sign = value < 0 ? -1 : 1
  const abs = Math.abs(value)
  const base = Math.floor(abs)
  const diff = abs - base
  let rounded = base
  if (mode === 'UP') {
    rounded = diff === 0 ? base : base + 1
  } else if (mode === 'HALF_DOWN') {
    rounded = diff > 0.5 ? base + 1 : base
  } else if (mode === 'HALF_EVEN') {
    if (diff > 0.5 || (diff === 0.5 && base % 2 === 1)) rounded = base + 1
  } else if (mode === 'HALF_UP') {
    if (diff >= 0.5) rounded = base + 1
  }
  return sign * rounded
}

function localeTag(): string {
  return i18n.global.locale.value === 'en' ? 'en-US' : 'id-ID'
}

function toNumber(value: number | string | null | undefined): number | null {
  if (value === null || value === undefined || value === '') return null
  const n = typeof value === 'string' ? Number(value) : value
  if (!Number.isFinite(n)) return null
  return n === 0 ? 0 : n
}

const numberFormatters = new Map<string, Intl.NumberFormat>()

function cachedNumberFormat(
  key: string,
  make: () => Intl.NumberFormat,
): Intl.NumberFormat {
  const hit = numberFormatters.get(key)
  if (hit) return hit
  const created = make()
  numberFormatters.set(key, created)
  return created
}

function makeNumberFormat(
  locale: string,
  options: Record<string, unknown>,
): Intl.NumberFormat {
  return new Intl.NumberFormat(
    locale,
    options as Intl.NumberFormatOptions,
  )
}

function moneyFormatter(): Intl.NumberFormat {
  const locale = localeTag()
  const digits = moneyConfig.fractionDigits
  const rounding =
    INTL_ROUNDING_MODE[moneyConfig.roundingMode] ?? 'halfExpand'
  const key = `money|${locale}|${moneyConfig.currencyCode}|${digits}|${rounding}`
  let currency = moneyConfig.currencyCode
  if (!/^[A-Z]{3}$/.test(currency)) currency = DEFAULT_MONEY_CONFIG.currencyCode
  try {
    return cachedNumberFormat(key, () =>
      makeNumberFormat(locale, {
        style: 'currency',
        currency,
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
        roundingMode: rounding,
      }),
    )
  } catch {
    currency = DEFAULT_MONEY_CONFIG.currencyCode
    return cachedNumberFormat(
      `money|${locale}|${currency}|${digits}|${rounding}`,
      () =>
        makeNumberFormat(locale, {
          style: 'currency',
          currency,
          minimumFractionDigits: digits,
          maximumFractionDigits: digits,
          roundingMode: rounding,
        }),
    )
  }
}

function decimalFormatter(
  maxFractionDigits: number,
): Intl.NumberFormat {
  const locale = localeTag()
  return cachedNumberFormat(`decimal|${locale}|${maxFractionDigits}`, () =>
    makeNumberFormat(locale, {
      minimumFractionDigits: 0,
      maximumFractionDigits: maxFractionDigits,
      roundingMode: 'halfExpand',
    }),
  )
}

export const CURRENCY_CODES = [
  'IDR',
  'USD',
  'SGD',
  'MYR',
  'EUR',
  'GBP',
  'JPY',
  'AUD',
] as const

export function getBaseCurrencyCode(): string {
  return moneyConfig.currencyCode
}

export function formatMoney(
  value: number | string | null | undefined,
): string {
  const n = toNumber(value)
  return n === null ? '' : moneyFormatter().format(n)
}

export const CURRENCY_FRACTION_DIGITS: Record<string, number> = {
  IDR: 0,
  JPY: 0,
}

const foreignMoneyFormatters = new Map<string, Intl.NumberFormat>()

export function formatMoneyInCurrency(
  value: number | string | null | undefined,
  currencyCode: string | null | undefined,
): string {
  const n = toNumber(value)
  if (n === null) return ''
  const code = validCurrencyCode(currencyCode ?? undefined)
  if (!code || code === moneyConfig.currencyCode) {
    return moneyFormatter().format(n)
  }
  const digits = CURRENCY_FRACTION_DIGITS[code] ?? 2
  const locale = localeTag()
  const key = `${locale}|${code}|${digits}`
  let formatter = foreignMoneyFormatters.get(key)
  if (!formatter) {
    try {
      formatter = makeNumberFormat(locale, {
        style: 'currency',
        currency: code,
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      })
    } catch {
      formatter = moneyFormatter()
    }
    foreignMoneyFormatters.set(key, formatter)
  }
  return formatter.format(n)
}

export function formatUnitCost(
  value: number | string | null | undefined,
): string {
  const n = toNumber(value)
  return n === null ? '' : decimalFormatter(4).format(n)
}

export function formatQuantity(
  value: number | string | null | undefined,
): string {
  const n = toNumber(value)
  return n === null ? '' : decimalFormatter(4).format(n)
}

export function formatPercent(
  value: number | string | null | undefined,
): string {
  const n = toNumber(value)
  return n === null ? '' : decimalFormatter(2).format(n)
}

export function formatNumber(
  value: number | string | null | undefined,
): string {
  const n = toNumber(value)
  return n === null ? '' : decimalFormatter(0).format(n)
}

function validDateFormat(value: string | undefined): DateFormat | null {
  const cleaned = (value ?? '').trim()
  return (DATE_FORMATS as readonly string[]).includes(cleaned)
    ? (cleaned as DateFormat)
    : null
}

export const dateFormat = ref<DateFormat>(
  validDateFormat(window.dateFormat) ?? DEFAULT_DATE_FORMAT,
)

export function applyDateFormat(patch: { dateFormat?: string }): void {
  const value = validDateFormat(patch.dateFormat)
  if (value) dateFormat.value = value
}

export function getDateFormat(): DateFormat {
  return dateFormat.value
}

export const datePickerFormat = computed(() => {
  const pattern = dateFormat.value
  return pattern
    .replace(/yyyy/g, 'YYYY')
    .replace(/MMM/g, 'MMM')
    .replace(/dd/g, 'DD')
    .replace(/mm/g, 'MM')
})

const shortMonthFormatters = new Map<string, Intl.DateTimeFormat>()

function shortMonthFormatter(): Intl.DateTimeFormat {
  const locale = localeTag()
  let formatter = shortMonthFormatters.get(locale)
  if (!formatter) {
    formatter = new Intl.DateTimeFormat(locale, { month: 'short' })
    shortMonthFormatters.set(locale, formatter)
  }
  return formatter
}

export function formatDateWithPattern(
  value: Date,
  pattern: string = dateFormat.value,
): string {
  return pattern.replace(/yyyy|MMM|dd|mm/g, (token) => {
    if (token === 'yyyy') return String(value.getFullYear()).padStart(4, '0')
    if (token === 'MMM') return shortMonthFormatter().format(value)
    if (token === 'dd') return String(value.getDate()).padStart(2, '0')
    return String(value.getMonth() + 1).padStart(2, '0')
  })
}

export function dateFormatPreview(pattern: string): string {
  return formatDateWithPattern(new Date(2022, 2, 23), pattern)
}

function parseDateValue(value: string): Date | null {
  const dateOnly = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value.trim())
  const parsed = dateOnly
    ? new Date(
        Number(dateOnly[1]),
        Number(dateOnly[2]) - 1,
        Number(dateOnly[3]),
      )
    : new Date(value)
  return Number.isNaN(parsed.getTime()) ? null : parsed
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return ''
  const d = parseDateValue(value)
  if (!d) return ''
  return formatDateWithPattern(d)
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return ''
  const d = parseDateValue(value)
  if (!d) return ''
  const hour12 =
    timeFormat.value === '12h' ||
    (timeFormat.value === 'auto' && i18n.global.locale.value === 'en')
  const time = new Intl.DateTimeFormat(localeTag(), {
    hour: '2-digit',
    minute: '2-digit',
    hour12,
  }).format(d)
  return `${formatDateWithPattern(d)} ${time}`
}
