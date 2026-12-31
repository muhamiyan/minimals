<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { Button, ScrollArea, Spinner, Tooltip } from 'frappe-ui'
import {
  List,
  ListCell,
  ListHeaderCell,
  ListRow,
  ListRows,
} from 'frappe-ui/list'

import type { FilterField, FilterRow } from '@/shared/components/filter-types'
import ListHead from '@/shared/components/ListHead.vue'
import ListIndexCell from '@/shared/components/ListIndexCell.vue'
import ListPaginator from '@/shared/components/ListPaginator.vue'
import ListState from '@/shared/components/ListState.vue'
import StatusPill from '@/shared/components/StatusPill.vue'
import { formatDate } from '@/shared/format'
import { useListControls } from '@/shared/composables/useListControls'

import { useTransactionsStore, type TransactionListItem } from '../store'
import { transactionFiltersToQuery } from '../filterOptions'

const props = defineProps<{
  filterFields: FilterField[]
}>()

const filters = defineModel<FilterRow[]>('filters', { required: true })

const { t } = useI18n()
const store = useTransactionsStore()
const gateReady = ref(false)
const router = useRouter()

const empty = computed(
  () => !store.loading && store.items.length === 0,
)

const statusTheme = new Map<string, 'gray' | 'green' | 'red'>([
  ['DRAFT', 'gray'],
  ['POSTED', 'green'],
  ['VOID', 'red'],
])

const statusLabelMap = new Map<string, string>([
  ['DRAFT', t('transactions.status.draft')],
  ['POSTED', t('transactions.status.posted')],
  ['VOID', t('transactions.status.void')],
])

const statusLabel = computed(() => statusLabelMap)

const columns = {
  base: ['minmax(0,1fr)', 'minmax(0,1.6fr)', '5.5rem'],
  md: [
    '2rem',
    'minmax(6rem,0.9fr)',
    'minmax(0,1.8fr)',
    '5.5rem',
    '6rem',
  ],
  lg: [
    '2rem',
    'minmax(8rem,0.9fr)',
    'minmax(12rem,2fr)',
    '6.5rem',
    'minmax(8rem,1fr)',
    '6rem',
  ],
}

const isFiltered = computed(() => filters.value.length > 0)

const { perPage, reload: refresh, goToPage } = useListControls({
  setPage: (page) => {
    store.page = page
  },
  fetch: (query) => {
    store.list({
      ...transactionFiltersToQuery(filters.value),
      page: store.page,
      perPage: query.perPage,
    })
  },
})

watch(filters, () => {
  store.page = 1
  refresh()
})

function filterLabel(row: FilterRow): string {
  const field = props.filterFields.find(
    (candidate) => candidate.fieldname === row.fieldname,
  )
  const option = field?.options?.find(
    (candidate) => String(candidate.value) === String(row.value),
  )
  return `${field?.label ?? row.fieldname}: ${option?.label ?? String(row.value)}`
}

function removeFilter(id: string) {
  filters.value = filters.value.filter((row) => row.id !== id)
}

function openRow(item: TransactionListItem) {
  router.push({ name: 'TransactionDetail', params: { id: item.id } })
}

onMounted(async () => {
  try {
    store.page = 1
    await store.list({
      ...transactionFiltersToQuery(filters.value),
      page: 1,
      perPage: perPage.value,
    })
  } finally {
    gateReady.value = true
  }
})
</script>

<template>
  <div v-if="!gateReady" class="flex justify-center py-10">
    <Spinner />
  </div>
  <div v-else class="flex min-h-0 flex-1 flex-col">
    <div v-if="filters.length" class="flex shrink-0 flex-wrap items-center gap-1.5 pb-2">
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
        :icon="isFiltered ? 'lucide-search-x' : 'lucide-receipt-text'"
        :empty-message="isFiltered ? t('transactions.list.emptySearch') : t('transactions.list.empty')"
      >
        <div class="max-w-full">
        <ScrollArea orientation="both" class="-mx-5 h-full min-h-0" viewport-class="px-5 pb-1">
        <div class="-mx-3 min-w-fit">
        <List
          :row-height="48"
          :columns="columns"
          class="text-base text-ink-gray-7 list-gap-0 list-row-px-3"
        >
          <ListHead>
            <ListHeaderCell class="max-md:hidden justify-end pe-2">#</ListHeaderCell>
            <ListHeaderCell>{{ t('transactions.list.transactionNumber') }}</ListHeaderCell>
            <ListHeaderCell>{{ t('transactions.form.description') }}</ListHeaderCell>
            <ListHeaderCell class="max-md:hidden">{{ t('transactions.form.date') }}</ListHeaderCell>
            <ListHeaderCell class="max-lg:hidden">{{ t('transactions.form.template') }}</ListHeaderCell>
            <ListHeaderCell>{{ t('transactions.list.status') }}</ListHeaderCell>
          </ListHead>
          <ListRows :items="store.items" v-slot="{ item, index }">
            <ListRow :value="item.id" @click="openRow(item)">
              <ListIndexCell
                class="max-md:hidden"
                :page="store.page"
                :per-page="perPage"
                :index="index"
              />
              <ListCell class="min-w-0">
                <Tooltip :text="item.transactionNumber || '—'">
                  <span class="truncate text-p-sm text-ink-gray-5">{{ item.transactionNumber || '—' }}</span>
                </Tooltip>
              </ListCell>
              <ListCell class="min-w-0">
                <Tooltip :text="item.description">
                  <span class="truncate text-p-sm text-ink-gray-5">
                    {{ item.description }}
                  </span>
                </Tooltip>
              </ListCell>
              <ListCell class="max-md:hidden">
                <span class="truncate text-p-sm text-ink-gray-5">{{ formatDate(item.transactionDate) }}</span>
              </ListCell>
              <ListCell class="max-lg:hidden">
                <Tooltip :text="item.templateName || t('transactions.manual.manualJournal')">
                  <span class="truncate text-p-sm text-ink-gray-5">
                    {{ item.templateName || t('transactions.manual.manualJournal') }}
                  </span>
                </Tooltip>
              </ListCell>
              <ListCell>
                <StatusPill
                  :status="statusLabel.get(item.status) ?? item.status"
                  :theme="statusTheme.get(item.status) ?? 'gray'"
                />
              </ListCell>
            </ListRow>
          </ListRows>
        </List>
        </div>
        </ScrollArea>
        </div>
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
</template>
