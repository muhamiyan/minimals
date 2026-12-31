<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { Button } from 'frappe-ui'

import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import ExportDialog, { type ExportColumn } from '@/shared/components/ExportDialog.vue'
import FilterDropdown from '@/shared/components/FilterDropdown.vue'
import type { FilterField, FilterRow } from '@/shared/components/filter-types'
import { useListExport } from '@/shared/composables/useListExport'

import TransactionsList from '../components/TransactionsList.vue'
import {
  transactionFiltersToQuery,
  useTransactionFilterOptions,
} from '../filterOptions'
import { useTransactionsStore } from '../store'

const { t } = useI18n()
const router = useRouter()
const store = useTransactionsStore()

const transactionFilters = ref<FilterRow[]>([])

const { statusOptions, categoryOptions } = useTransactionFilterOptions()

const transactionFilterFields = computed<FilterField[]>(() => [
  { fieldname: 'search', label: t('transactions.list.search'), fieldtype: 'Text' },
  {
    fieldname: 'status',
    label: t('transactions.list.status'),
    fieldtype: 'Select',
    options: statusOptions.value,
  },
  {
    fieldname: 'category',
    label: t('templates.editor.category'),
    fieldtype: 'Select',
    options: categoryOptions.value,
  },
  { fieldname: 'from', label: t('transactions.gl.from'), fieldtype: 'Date', conditions: ['>='] },
  { fieldname: 'to', label: t('transactions.gl.to'), fieldtype: 'Date', conditions: ['<='] },
])

const exportColumns = computed<ExportColumn[]>(() => [
  { key: 'transactionNumber', label: t('transactions.list.journalNumber') },
  { key: 'description', label: t('transactions.form.description') },
  { key: 'transactionDate', label: t('transactions.form.date') },
  { key: 'templateName', label: t('transactions.form.template') },
  { key: 'totalDebit', label: t('transactions.list.totalDebit') },
  { key: 'totalCredit', label: t('transactions.list.totalCredit') },
  { key: 'status', label: t('transactions.list.status') },
])

const {
  open: exportOpen,
  rows: exportRows,
  loading: exporting,
  prepare: prepareExport,
} = useListExport()

function openExport() {
  return prepareExport(() =>
    store.fetchAllTransactions(
      transactionFiltersToQuery(transactionFilters.value),
    ),
  )
}
</script>

<template>
  <AppPageHeader>
    <template #default>
      <Button
        variant="subtle"
        theme="gray"
        :label="t('shared.export')"
        :tooltip="t('shared.export')"
        :loading="exporting"
        :disabled="store.total === 0"
        @click="openExport"
      />
      <FilterDropdown
        v-model="transactionFilters"
        :fields="transactionFilterFields"
      />
      <Button
        variant="solid"
        icon-left="lucide-plus"
        data-tour="new-transaction"
        :label="t('transactions.list.newTransaction')"
        @click="router.push({ name: 'TransactionNew' })"
      />
    </template>
    <template #suffix>
      <Button
        variant="ghost"
        icon="lucide-download"
        :label="t('shared.export')"
        :tooltip="t('shared.export')"
        :loading="exporting"
        :disabled="store.total === 0"
        @click="openExport"
      />
      <FilterDropdown
        v-model="transactionFilters"
        :fields="transactionFilterFields"
        icon-only
      />
      <Button
        variant="ghost"
        icon="lucide-plus"
        data-tour="new-transaction"
        :label="t('transactions.list.newTransaction')"
        @click="router.push({ name: 'TransactionNew' })"
      />
    </template>
  </AppPageHeader>

  <div
    class="mx-auto flex min-h-[calc(100dvh-7rem)] w-full max-w-6xl flex-col px-5 sm:min-h-[calc(100dvh-3rem)]"
  >
    <TransactionsList
      v-model:filters="transactionFilters"
      :filter-fields="transactionFilterFields"
    />
  </div>

  <ExportDialog
    v-model:open="exportOpen"
    :rows="exportRows"
    :columns="exportColumns"
    filename="transactions"
  />
</template>
