import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

import type { FilterRow } from '@/shared/components/filter-types'

function filterValue(rows: FilterRow[], fieldname: string): string | undefined {
  const row = rows.find((item) => item.fieldname === fieldname && item.value)
  return row ? String(row.value) : undefined
}

/** Filter rows from the header panel, as the transactions list query takes them. */
export function transactionFiltersToQuery(rows: FilterRow[]): {
  search?: string
  status?: string
  category?: string
  from?: string
  to?: string
} {
  return {
    search: filterValue(rows, 'search'),
    status: filterValue(rows, 'status'),
    category: filterValue(rows, 'category'),
    from: filterValue(rows, 'from'),
    to: filterValue(rows, 'to'),
  }
}

export function journalFiltersToQuery(rows: FilterRow[]): {
  search?: string
  accountId?: string
} {
  return {
    search: filterValue(rows, 'search'),
    accountId: filterValue(rows, 'account'),
  }
}

/** Option lists shared by the transactions list and its header filter panel. */
export function useTransactionFilterOptions() {
  const { t } = useI18n()

  const statusOptions = computed(() => [
    { label: t('transactions.status.draft'), value: 'DRAFT' },
    { label: t('transactions.status.posted'), value: 'POSTED' },
    { label: t('transactions.status.void'), value: 'VOID' },
  ])

  const categoryOptions = computed(() => [
    { label: t('templates.category.income'), value: 'INCOME' },
    { label: t('templates.category.expense'), value: 'EXPENSE' },
    { label: t('templates.category.payment'), value: 'PAYMENT' },
    { label: t('templates.category.receipt'), value: 'RECEIPT' },
    { label: t('templates.category.transfer'), value: 'TRANSFER' },
  ])

  return { statusOptions, categoryOptions }
}
