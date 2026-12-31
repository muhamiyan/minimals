<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { Button, ScrollArea, Spinner, Tooltip } from 'frappe-ui'
import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import ListState from '@/shared/components/ListState.vue'
import {
  List,
  ListCell,
  ListHeaderCell,
  ListRow,
  ListRows,
} from 'frappe-ui/list'

import FilterDropdown from '@/shared/components/FilterDropdown.vue'
import type { FilterField, FilterRow } from '@/shared/components/filter-types'
import ExportDialog, { type ExportColumn } from '@/shared/components/ExportDialog.vue'
import ListHead from '@/shared/components/ListHead.vue'
import ListIndexCell from '@/shared/components/ListIndexCell.vue'
import ListPaginator from '@/shared/components/ListPaginator.vue'
import StatusPill from '@/shared/components/StatusPill.vue'
import { useListControls } from '@/shared/composables/useListControls'
import { useListExport } from '@/shared/composables/useListExport'
import { formatDate, formatMoney } from '@/shared/format'
import { useCoaStore } from '@/features/coa/store'

import { useJournalsStore, type JournalEntryListItem } from '../store'
import { journalFiltersToQuery } from '../filterOptions'

const { t } = useI18n()
const store = useJournalsStore()
const gateReady = ref(false)
const coa = useCoaStore()
const router = useRouter()

const empty = computed(
  () => !store.loading && store.items.length === 0,
)

const columns = {
  base: ['2rem', 'minmax(0,1fr)', 'minmax(0,1fr)', '5.5rem'],
  md: [
    '2rem',
    'minmax(10rem,1.4fr)',
    'minmax(7rem,1fr)',
    '6rem',
    'minmax(10rem,1.4fr)',
    '6.5rem',
    '6.5rem',
  ],
  lg: [
    '2rem',
    'minmax(10rem,1.4fr)',
    'minmax(8rem,1fr)',
    '6.5rem',
    'minmax(12rem,1.6fr)',
    '6.5rem',
    '6.5rem',
    '6rem',
    '6rem',
  ],
}

const statusTheme = new Map<string, 'gray' | 'green' | 'red'>([
  ['DRAFT', 'gray'],
  ['POSTED', 'green'],
  ['VOID', 'red'],
])

const statusLabels = computed(
  () =>
    new Map<string, string>([
      ['DRAFT', t('transactions.status.draft')],
      ['POSTED', t('transactions.status.posted')],
      ['VOID', t('transactions.status.void')],
    ]),
)

const filters = ref<FilterRow[]>([])
const isFiltered = computed(() => filters.value.length > 0)

const filterFields = computed<FilterField[]>(() => [
  { fieldname: 'search', label: t('transactions.journals.search'), fieldtype: 'Text' },
  {
    fieldname: 'account',
    label: t('transactions.journals.filterAccount'),
    fieldtype: 'Select',
    options: coa.accountOptions,
  },
])

const { perPage, reload: refresh, goToPage } = useListControls({
  setPage: (page) => {
    store.page = page
  },
  fetch: (query) => {
    store.listJournals({
      ...journalFiltersToQuery(filters.value),
      page: store.page,
      perPage: query.perPage,
    })
  },
})

async function onFiltersChange(rows: FilterRow[]) {
  filters.value = rows
  store.page = 1
  await refresh()
}

function filterLabel(row: FilterRow): string {
  const field = filterFields.value.find(
    (candidate) => candidate.fieldname === row.fieldname,
  )
  const option = field?.options?.find(
    (candidate) => String(candidate.value) === String(row.value),
  )
  return `${field?.label ?? row.fieldname}: ${option?.label ?? String(row.value)}`
}

async function removeFilter(id: string) {
  await onFiltersChange(filters.value.filter((row) => row.id !== id))
}

async function clearFilters() {
  await onFiltersChange([])
}

function openTransaction(item: JournalEntryListItem) {
  router.push({
    name: 'TransactionDetail',
    params: { id: item.transactionId },
  })
}

const exportColumns = computed<ExportColumn[]>(() => [
  { key: 'journalNumber', label: t('transactions.list.journalNumber') },
  { key: 'transactionNumber', label: t('transactions.journals.transactionNumber') },
  { key: 'transactionDate', label: t('transactions.form.date') },
  { key: 'accountCode', label: t('transactions.form.account') },
  { key: 'accountName', label: t('transactions.form.account') },
  { key: 'debitAmount', label: t('transactions.manual.debit') },
  { key: 'creditAmount', label: t('transactions.manual.credit') },
  { key: 'createdOn', label: t('transactions.journals.createdOn') },
])

const {
  open: exportOpen,
  rows: exportRows,
  loading: exporting,
  prepare: prepareExport,
} = useListExport()

function openExport() {
  return prepareExport(() =>
    store.fetchAllJournals(journalFiltersToQuery(filters.value)),
  )
}

function goCreate() {
  router.push({ name: 'ManualJournalNew' })
}

onMounted(async () => {
  try {
    await Promise.all([
      coa.fetchAccounts(),
      store.listJournals({ page: 1, perPage: perPage.value }),
    ])
  } finally {
    gateReady.value = true
  }
})
</script>

<template>
  <AppPageHeader>
    <template #default>
      <Button
        variant="subtle"
        theme="gray"
        :label="t('shared.export')"
        :tooltip="t('shared.export')"
        :disabled="store.total === 0"
        :loading="exporting"
        @click="openExport"
      />
      <FilterDropdown
        v-model="filters"
        :fields="filterFields"
        @change="onFiltersChange"
      />
      <Button
        variant="solid"
        icon-left="lucide-pencil-line"
        data-tour="manual-journal"
        :label="t('transactions.manual.manualJournal')"
        :tooltip="t('tooltip.manualJournal')"
        @click="goCreate"
      />
    </template>
    <template #suffix>
      <Button
        variant="ghost"
        theme="gray"
        icon="lucide-download"
        :label="t('shared.export')"
        :tooltip="t('tooltip.export')"
        :disabled="store.total === 0"
        :loading="exporting"
        @click="openExport"
      />
      <FilterDropdown
        v-model="filters"
        :fields="filterFields"
        icon-only
        @change="onFiltersChange"
      />
      <Button
        variant="ghost"
        theme="gray"
        icon="lucide-pencil-line"
        data-tour="manual-journal"
        :label="t('transactions.manual.manualJournal')"
        :tooltip="t('tooltip.manualJournal')"
        @click="goCreate"
      />
    </template>
  </AppPageHeader>

  <div v-if="!gateReady" class="flex justify-center py-10">
    <Spinner />
  </div>
  <div
    v-else
    class="mx-auto flex min-h-[calc(100dvh-7rem)] w-full max-w-6xl flex-col px-5 sm:min-h-[calc(100dvh-3rem)]"
  >
    <div class="flex min-h-0 flex-1 flex-col">
      <div v-if="filters.length" class="flex flex-wrap items-center gap-1.5 pb-2">
        <div
          v-for="row in filters"
          :key="row.id"
          class="inline-flex min-w-0 items-center gap-1 rounded-4 bg-surface-gray-2 py-0.5 pe-1 ps-2 text-sm text-ink-gray-7"
        >
          <span class="truncate">{{ filterLabel(row) }}</span>
          <Button
            icon="lucide-x"
            variant="ghost"
            size="xs"
            :label="t('shared.removeFilter')"
            @click="removeFilter(row.id)"
          />
        </div>
      </div>

      <div class="min-h-0 flex-1">
        <ListState
          :loading="store.loading"
          :error="store.error || null"
          :empty="empty"
          :icon="isFiltered ? 'lucide-search-x' : 'lucide-book-open'"
          :empty-message="isFiltered ? t('transactions.journals.emptySearch') : t('transactions.journals.empty')"
        >
          <template #action>
            <Button
              v-if="isFiltered"
              class="mt-2"
              :label="t('shared.clearFilters')"
              @click="clearFilters"
            />
            <Button
              v-else
              class="mt-2"
              variant="solid"
              theme="gray"
              icon-left="lucide-pencil-line"
              :label="t('transactions.manual.manualJournal')"
              :tooltip="t('tooltip.manualJournal')"
              @click="goCreate"
            />
          </template>
          <ScrollArea orientation="both" class="-mx-5 h-full min-h-0" viewport-class="px-5 pb-1">
          <div class="-mx-3 min-w-fit">
          <List
            :row-height="48"
            :columns="columns"
            class="text-base text-ink-gray-7 list-gap-0 list-row-px-3"
          >
            <ListHead>
              <ListHeaderCell class="justify-end pe-2">#</ListHeaderCell>
              <ListHeaderCell>{{ t('transactions.list.journalNumber') }}</ListHeaderCell>
              <ListHeaderCell class="max-md:hidden">{{ t('transactions.journals.transactionNumber') }}</ListHeaderCell>
              <ListHeaderCell class="max-md:hidden">{{ t('transactions.form.date') }}</ListHeaderCell>
              <ListHeaderCell>{{ t('transactions.form.account') }}</ListHeaderCell>
              <ListHeaderCell class="justify-end pe-2">{{ t('transactions.manual.debit') }}</ListHeaderCell>
              <ListHeaderCell class="max-md:hidden justify-end pe-2">{{ t('transactions.manual.credit') }}</ListHeaderCell>
              <ListHeaderCell class="max-lg:hidden">{{ t('transactions.list.status') }}</ListHeaderCell>
              <ListHeaderCell class="max-lg:hidden">{{ t('transactions.journals.createdOn') }}</ListHeaderCell>
            </ListHead>
            <ListRows :items="store.items" v-slot="{ item, index }">
              <ListRow :value="item.id" @click="openTransaction(item)">
                <ListIndexCell
                  :page="store.page"
                  :per-page="perPage"
                  :index="index"
                />
                <ListCell>
                  <Tooltip
                    :text="
                      item.isReversal
                        ? t('transactions.detail.reversal')
                        : item.journalNumber
                    "
                  >
                    <span
                      class="truncate"
                      :class="item.isReversal ? 'text-ink-amber-6' : ''"
                    >
                      {{ item.journalNumber }}
                    </span>
                  </Tooltip>
                </ListCell>
                <ListCell class="max-md:hidden">
                  <span class="truncate text-p-sm text-ink-gray-5">{{ item.transactionNumber || '—' }}</span>
                </ListCell>
                <ListCell class="max-md:hidden">
                  <span class="truncate text-p-sm text-ink-gray-5">{{ formatDate(item.transactionDate) || '—' }}</span>
                </ListCell>
                <ListCell>
                  <Tooltip :text="`${item.accountCode} — ${item.accountName}`">
                    <span class="truncate text-p-sm text-ink-gray-5">
                      {{ item.accountCode }} — {{ item.accountName }}
                    </span>
                  </Tooltip>
                </ListCell>
                <ListCell class="justify-end pe-2">
                  <span class="text-p-sm text-ink-gray-8">{{ formatMoney(item.debitAmount) }}</span>
                </ListCell>
                <ListCell class="max-md:hidden justify-end pe-2">
                  <span class="text-p-sm text-ink-gray-8">{{ formatMoney(item.creditAmount) }}</span>
                </ListCell>
                <ListCell class="max-lg:hidden">
                  <Tooltip :text="t('tooltip.journalStatus')">
                    <StatusPill
                      v-if="item.transactionStatus"
                      :status="statusLabels.get(item.transactionStatus) ?? item.transactionStatus"
                      :theme="statusTheme.get(item.transactionStatus) ?? 'gray'"
                    />
                    <span v-else class="text-p-sm text-ink-gray-4">—</span>
                  </Tooltip>
                </ListCell>
                <ListCell class="max-lg:hidden">
                  <span class="truncate text-p-sm text-ink-gray-5">{{ formatDate(item.createdOn) || '—' }}</span>
                </ListCell>
              </ListRow>
            </ListRows>
          </List>
          </div>
          </ScrollArea>
        </ListState>
      </div>

      <ListPaginator
        v-if="!store.loading && !store.error && !empty"
        class="shrink-0"
        :total="store.total"
        :page="store.page"
        :per-page="perPage"
        @update:page="goToPage"
        @update:per-page="perPage = $event"
      />
    </div>
  </div>

  <ExportDialog
    v-model:open="exportOpen"
    :rows="exportRows"
    :columns="exportColumns"
    filename="journals"
  />
</template>
