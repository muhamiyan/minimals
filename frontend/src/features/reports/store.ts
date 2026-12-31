import { defineStore } from 'pinia'
import { ref } from 'vue'

import { i18n } from '@/app/i18n'
import { api, getErrorMessage } from '@/shared/api'

export interface GeneralLedgerRow {
  type: 'opening' | 'entry' | 'total' | 'closing' | 'empty'
  index?: number | null
  accountId?: string | null
  accountCode?: string | null
  accountName?: string | null
  groupLabel?: string | null
  date?: string | null
  debit?: string
  credit?: string
  balance?: string
  refName?: string | null
  refType?: string | null
  transactionId?: string | null
  description?: string | null
  isCancelled?: boolean
}

export interface GeneralLedgerReport {
  fromDate: string
  toDate: string
  groupBy: string
  ascending: boolean
  entryCount: number
  rows: GeneralLedgerRow[]
}

export interface ReportRefOption {
  value: string
  label: string
  refType: string
}

export interface ReportFilterOptions {
  refTypes: string[]
  refNames: ReportRefOption[]
}

export interface StatementPeriod {
  key: string
  fromDate: string
  toDate: string
}

export interface StatementRow {
  type:
    | 'account'
    | 'total'
    | 'empty'
    | 'profit'
    | 'provisional_profit'
    | 'credit_total'
    | 'earlier_profit'
    | 'total_grand'
  accountId?: string | null
  accountCode?: string | null
  accountName?: string | null
  accountType?: string | null
  indent: number
  isGroup: boolean
  values: (string | null)[]
}

export interface StatementReport {
  fromDate: string
  toDate: string
  periods: StatementPeriod[]
  rows: StatementRow[]
}

export interface TrialBalanceReport {
  fromDate: string
  toDate: string
  rows: StatementRow[]
}

type Params = Record<string, string | number | boolean | undefined>

export const useReportsStore = defineStore('reports', () => {
  const loading = ref(false)
  const error = ref('')

  async function request<T>(
    url: string,
    params: Params | undefined,
    fallbackKey: string,
  ): Promise<T | null> {
    loading.value = true
    error.value = ''
    try {
      const { data } = await api.get<T>(url, {
        params: cleanParams(params),
      })
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t(fallbackKey))
      return null
    } finally {
      loading.value = false
    }
  }

  function generalLedger(params: Params) {
    return request<GeneralLedgerReport>(
      '/reports/general-ledger',
      params,
      'reports.errors.loadGeneralLedger',
    )
  }

  function filterOptions() {
    return request<ReportFilterOptions>(
      '/reports/general-ledger/options',
      undefined,
      'reports.errors.loadOptions',
    )
  }

  function profitLossStatement(params: Params) {
    return request<StatementReport>(
      '/reports/profit-loss-statement',
      params,
      'reports.errors.loadProfitLossStatement',
    )
  }

  function balanceSheet(params: Params) {
    return request<StatementReport>(
      '/reports/balance-sheet',
      params,
      'reports.errors.loadBalanceSheet',
    )
  }

  function trialBalance(params: Params) {
    return request<TrialBalanceReport>(
      '/reports/trial-balance',
      params,
      'reports.errors.loadTrialBalance',
    )
  }

  return {
    loading,
    error,
    generalLedger,
    filterOptions,
    profitLossStatement,
    balanceSheet,
    trialBalance,
  }
})

function cleanParams(params: Params | undefined) {
  if (!params) return undefined
  const out: Record<string, string | number | boolean> = {}
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === '') continue
    out[key] = value
  }
  return out
}
