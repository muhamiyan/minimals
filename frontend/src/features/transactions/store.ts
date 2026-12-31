import { defineStore } from 'pinia'
import { ref } from 'vue'

import { i18n } from '@/app/i18n'
import { api, getErrorMessage } from '@/shared/api'

export interface JournalEntry {
  id: string
  journalNumber: string
  transactionId: string
  transactionStatus?: string | null
  accountId: string
  accountCode: string | null
  accountName: string | null
  debitAmount: string
  creditAmount: string
  isReversal: boolean
  reversedEntryId: string | null
  createdOn: string | null
}

export interface TransactionMapping {
  id: string
  transactionId: string
  templateLineId: string
  accountId: string
  accountCode: string | null
  accountName: string | null
  createdOn: string | null
}

export interface TransactionVariable {
  id: string
  transactionId: string
  variableName: string
  variableValue: string
  createdOn: string | null
}

export interface TransactionListItem {
  id: string
  transactionNumber: string | null
  transactionDate: string
  templateId: string | null
  templateName: string | null
  projectId: string | null
  fiscalPeriodId?: string | null
  amount: string
  currencyCode: string
  exchangeRate: string
  baseAmount: string
  description: string
  referenceNumber: string | null
  notes: string | null
  closingEntry: boolean
  status: string
  voidReason: string | null
  voidNotes: string | null
  voidedAt: string | null
  voidedBy: string | null
  postedAt: string | null
  postedBy: string | null
  sourceDocumentType: string | null
  sourceDocumentId: string | null
  totalDebit: string
  totalCredit: string
  createdOn: string | null
  changedOn: string | null
}

export interface TransactionDetail extends TransactionListItem {
  entries: JournalEntry[]
  mappings: TransactionMapping[]
  variables: TransactionVariable[]
}

export interface TransactionLink {
  type: string
  id: string
  label: string
  status?: string
  startDate?: string
  endDate?: string
}

export interface PreviewLine {
  lineOrder: number
  position: string
  formula: string
  accountId: string | null
  accountHint: string | null
  amount: string
}

export interface AccountMappingPayload {
  templateLineId: string
  accountId: string
}

export interface TransactionPayload {
  templateId: string
  transactionDate: string
  fiscalPeriodId?: string | null
  amount: string
  currencyCode?: string
  exchangeRate?: string
  description: string
  referenceNumber?: string | null
  notes?: string | null
  accountMappings?: AccountMappingPayload[]
  variables?: Record<string, string>
}

export interface TransactionUpdatePayload {
  transactionDate?: string
  fiscalPeriodId?: string | null
  amount?: string
  currencyCode?: string
  exchangeRate?: string
  description?: string
  referenceNumber?: string | null
  notes?: string | null
  accountMappings?: AccountMappingPayload[]
}

export interface TransactionQuery {
  search?: string
  status?: string
  category?: string
  from?: string
  to?: string
  page?: number
  perPage?: number
}

export interface TransactionPage {
  items: TransactionListItem[]
  total: number
  page: number
  perPage: number
}

export interface VoidPayload {
  reason: string
  notes?: string | null
}

export interface GLEntry {
  journalNumber: string
  transactionDate: string
  debitAmount: string
  creditAmount: string
  runningBalance: string
}

export interface GL {
  accountId: string
  accountCode: string
  accountName: string
  normalBalance: string
  openingBalance: string
  closingBalance: string
  entries: GLEntry[]
}

export interface ManualLine {
  accountId: string
  position: string
  amount: string
}

export interface ManualJournalPayload {
  transactionDate: string
  fiscalPeriodId?: string | null
  description: string
  currencyCode?: string
  exchangeRate?: string
  referenceNumber?: string | null
  notes?: string | null
  lines: ManualLine[]
}

export interface JournalEntryListItem extends JournalEntry {
  transactionNumber: string | null
  transactionDate: string
}

export interface JournalQuery {
  search?: string
  accountId?: string
  page?: number
  perPage?: number
}

export interface JournalPage {
  items: JournalEntryListItem[]
  total: number
  page: number
  perPage: number
}

/** Big enough for most exports; the loops below still page past it. */
const EXPORT_PAGE_SIZE = 200

export const useTransactionsStore = defineStore('transactions', () => {
  const items = ref<TransactionListItem[]>([])
  const total = ref(0)
  const page = ref(1)
  const perPage = ref(20)
  const loading = ref(false)
  const error = ref('')

  function applyPage(data: TransactionPage) {
    items.value = data.items
    total.value = data.total
    page.value = data.page
    perPage.value = data.perPage
  }

  async function list(query: TransactionQuery = {}): Promise<boolean> {
    error.value = ''
    loading.value = true
    try {
      const params: Record<string, string | number> = {
        page: query.page ?? page.value,
        per_page: query.perPage ?? perPage.value,
      }
      if (query.search) params.search = query.search
      if (query.status) params.status = query.status
      if (query.category) params.category = query.category
      if (query.from) params.from = query.from
      if (query.to) params.to = query.to
      const { data } = await api.get<TransactionPage>('/transactions', {
        params,
      })
      applyPage(data)
      return true
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('transactions.errors.loadTransaction'))
      return false
    } finally {
      loading.value = false
    }
  }

  async function getTransaction(
    id: string,
  ): Promise<TransactionDetail | null> {
    error.value = ''
    try {
      const { data } = await api.get<TransactionDetail>(
        `/transactions/${id}`,
      )
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('transactions.errors.loadTransaction'))
      return null
    }
  }

  async function getTransactionLinks(
    id: string,
  ): Promise<TransactionLink[] | null> {
    error.value = ''
    try {
      const { data } = await api.get<{ items: TransactionLink[] }>(
        `/transactions/${id}/links`,
      )
      return data.items ?? []
    } catch (e: any) {
      error.value = getErrorMessage(
        e,
        i18n.global.t('transactions.errors.loadLinks'),
      )
      return null
    }
  }

  async function createTransaction(
    payload: TransactionPayload,
  ): Promise<TransactionDetail | null> {
    error.value = ''
    try {
      const { data } = await api.post<TransactionDetail>(
        '/transactions',
        payload,
      )
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('transactions.errors.saveTransaction'))
      return null
    }
  }

  async function updateTransaction(
    id: string,
    payload: TransactionUpdatePayload,
  ): Promise<TransactionDetail | null> {
    error.value = ''
    try {
      const { data } = await api.patch<TransactionDetail>(
        `/transactions/${id}`,
        payload,
      )
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('transactions.errors.updateTransaction'))
      return null
    }
  }

  async function deleteTransaction(id: string): Promise<boolean> {
    error.value = ''
    try {
      await api.delete(`/transactions/${id}`)
      return true
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('transactions.errors.deleteTransaction'))
      return false
    }
  }

  async function postTransaction(
    id: string,
  ): Promise<TransactionDetail | null> {
    error.value = ''
    try {
      const { data } = await api.post<TransactionDetail>(
        `/transactions/${id}/post`,
      )
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('transactions.errors.postTransaction'))
      return null
    }
  }

  async function voidTransaction(
    id: string,
    payload: VoidPayload,
  ): Promise<TransactionDetail | null> {
    error.value = ''
    try {
      const { data } = await api.post<TransactionDetail>(
        `/transactions/${id}/void`,
        payload,
      )
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('transactions.errors.voidTransaction'))
      return null
    }
  }

  async function preview(
    templateId: string,
    amount: string,
    variables: Record<string, string>,
    currencyCode?: string,
    exchangeRate?: string,
  ): Promise<PreviewLine[] | null> {
    error.value = ''
    try {
      const params: Record<string, string> = {
        templateId,
        amount,
      }
      if (currencyCode) params.currencyCode = currencyCode
      if (exchangeRate) params.exchangeRate = exchangeRate
      if (Object.keys(variables).length > 0) {
        params.variables = JSON.stringify(variables)
      }
      const { data } = await api.get<{ items: PreviewLine[] }>(
        '/transactions/preview',
        { params },
      )
      return data.items
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('transactions.errors.previewTransaction'))
      return null
    }
  }

  async function fetchAllTransactions(
    query: Omit<TransactionQuery, 'page' | 'perPage'> = {},
  ): Promise<TransactionListItem[]> {
    const all: TransactionListItem[] = []
    let current = 1
    try {
      while (true) {
        const params: Record<string, string | number> = {
          page: current,
          per_page: EXPORT_PAGE_SIZE,
        }
        if (query.search) params.search = query.search
        if (query.status) params.status = query.status
        if (query.category) params.category = query.category
        if (query.from) params.from = query.from
        if (query.to) params.to = query.to
        const { data } = await api.get<TransactionPage>('/transactions', {
          params,
        })
        const rows = data.items ?? []
        all.push(...rows)
        if (!rows.length || all.length >= (data.total ?? 0)) break
        current += 1
      }
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('transactions.errors.loadTransaction'))
    }
    return all
  }

  return {
    items,
    total,
    page,
    perPage,
    loading,
    error,
    list,
    fetchAllTransactions,
    getTransaction,
    getTransactionLinks,
    createTransaction,
    updateTransaction,
    deleteTransaction,
    postTransaction,
    voidTransaction,
    preview,
  }
})

export const useJournalsStore = defineStore('journals', () => {
  const items = ref<JournalEntryListItem[]>([])
  const total = ref(0)
  const page = ref(1)
  const perPage = ref(20)
  const loading = ref(false)
  const error = ref('')

  async function listJournals(
    query: JournalQuery = {},
  ): Promise<boolean> {
    error.value = ''
    loading.value = true
    try {
      const params: Record<string, string | number> = {
        page: query.page ?? page.value,
        per_page: query.perPage ?? perPage.value,
      }
      if (query.search) params.search = query.search
      if (query.accountId) params.accountId = query.accountId
      const { data } = await api.get<JournalPage>('/journals', {
        params,
      })
      items.value = data.items
      total.value = data.total
      page.value = data.page
      perPage.value = data.perPage
      return true
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('transactions.errors.loadJournals'))
      return false
    } finally {
      loading.value = false
    }
  }

  async function getAccountGl(
    accountId: string,
    from?: string,
    to?: string,
  ): Promise<GL | null> {
    error.value = ''
    try {
      const params: Record<string, string> = {}
      if (from) params.from = from
      if (to) params.to = to
      const { data } = await api.get<GL>(`/journals/gl/${accountId}`, {
        params,
      })
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('transactions.errors.loadGl'))
      return null
    }
  }

  async function getManualJournal(
    id: string,
  ): Promise<TransactionDetail | null> {
    error.value = ''
    try {
      const { data } = await api.get<TransactionDetail>(
        `/journals/manual/${id}`,
      )
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('transactions.errors.loadManualJournal'))
      return null
    }
  }

  async function createManualJournal(
    payload: ManualJournalPayload,
  ): Promise<TransactionDetail | null> {
    error.value = ''
    try {
      const { data } = await api.post<TransactionDetail>(
        '/journals/manual',
        payload,
      )
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('transactions.errors.saveManualJournal'))
      return null
    }
  }

  async function updateManualJournal(
    id: string,
    payload: ManualJournalPayload,
  ): Promise<TransactionDetail | null> {
    error.value = ''
    try {
      const { data } = await api.patch<TransactionDetail>(
        `/journals/manual/${id}`,
        payload,
      )
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('transactions.errors.updateManualJournal'))
      return null
    }
  }

  async function postManualJournal(
    id: string,
  ): Promise<TransactionDetail | null> {
    error.value = ''
    try {
      const { data } = await api.post<TransactionDetail>(
        `/journals/manual/${id}/post`,
      )
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('transactions.errors.postManualJournal'))
      return null
    }
  }

  async function fetchAllJournals(
    query: Omit<JournalQuery, 'page' | 'perPage'> = {},
  ): Promise<JournalEntryListItem[]> {
    const all: JournalEntryListItem[] = []
    let current = 1
    try {
      while (true) {
        const params: Record<string, string | number> = {
          page: current,
          per_page: EXPORT_PAGE_SIZE,
        }
        if (query.search) params.search = query.search
        if (query.accountId) params.accountId = query.accountId
        const { data } = await api.get<JournalPage>('/journals', { params })
        const rows = data.items ?? []
        all.push(...rows)
        if (!rows.length || all.length >= (data.total ?? 0)) break
        current += 1
      }
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('transactions.errors.loadJournals'))
    }
    return all
  }

  return {
    items,
    total,
    page,
    perPage,
    loading,
    error,
    listJournals,
    fetchAllJournals,
    getAccountGl,
    getManualJournal,
    createManualJournal,
    updateManualJournal,
    postManualJournal,
  }
})
