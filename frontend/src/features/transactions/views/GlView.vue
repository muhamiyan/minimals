<script setup lang="ts">
import ListHead from '@/shared/components/ListHead.vue'
import { useI18n } from 'vue-i18n'
import { onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import {
  ErrorMessage,
  ScrollArea,
  Skeleton,
  Spinner,
  TextInput,
} from 'frappe-ui'
import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import {
  List,
  ListCell,
  ListHeaderCell,
  ListRow,
  ListRows,
} from 'frappe-ui/list'

import { formatDate, formatMoney } from '@/shared/format'
import { usePageTitle } from '@/shared/pageTitle'
import { useCoaStore } from '@/features/coa/store'

import { useJournalsStore, type GL } from '../store'

const { t } = useI18n()
const route = useRoute()
const store = useJournalsStore()
const coa = useCoaStore()

const gateReady = ref(false)
const loading = ref(true)
const gl = ref<GL | null>(null)

usePageTitle(
  () => (gl.value ? `${gl.value.accountCode} - ${gl.value.accountName}` : null),
  () =>
    gl.value
      ? t('transactions.gl.description', {
          account: `${gl.value.accountCode} - ${gl.value.accountName}`,
        })
      : null,
)

const fromDate = ref('')
const toDate = ref('')

const columns = {
  base: ['minmax(0,1fr)', '9rem'],
  lg: [
    'minmax(0,1fr)',
    'minmax(0,1.2fr)',
    '9rem',
    '9rem',
    '10rem',
  ],
}

let filterTimer: ReturnType<typeof setTimeout> | null = null

watch([fromDate, toDate], () => {
  if (filterTimer) clearTimeout(filterTimer)
  filterTimer = setTimeout(loadGl, 300)
})

onMounted(async () => {
  try {
    await coa.fetchAccounts()
    await loadGl()
  } finally {
    gateReady.value = true
  }
})

async function loadGl() {
  loading.value = true
  try {
    gl.value = await store.getAccountGl(
      route.params.accountId as string,
      fromDate.value || undefined,
      toDate.value || undefined,
    )
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AppPageHeader :title="gl ? `${gl.accountCode} — ${gl.accountName}` : t('transactions.gl.title')" />

  <div v-if="!gateReady" class="flex justify-center py-10">
    <Spinner />
  </div>
  <div v-else class="mx-auto w-full max-w-6xl space-y-4 px-5 py-6">
    <div v-if="loading" class="space-y-3">
      <Skeleton class="h-10" />
      <Skeleton class="h-40" />
    </div>

    <div
      v-else-if="!gl"
      class="rounded-6 border border-outline-gray-1 bg-surface-elevation-2 p-6 text-center"
    >
      <span class="lucide-search size-8 text-ink-gray-4" aria-hidden="true" />
      <p class="mt-2 text-p-sm text-ink-gray-5">
        {{ store.error || t('transactions.gl.notFound') }}
      </p>
    </div>

    <template v-else>
      <div class="flex flex-wrap items-center gap-2">
        <div class="flex items-center gap-2">
          <span class="text-p-sm text-ink-gray-5 shrink-0">{{ t('transactions.gl.from') }}</span>
          <TextInput size="md"
            v-model="fromDate"
            type="date"
            class="w-44"
          />
        </div>
        <div class="flex items-center gap-2">
          <span class="text-p-sm text-ink-gray-5 shrink-0">{{ t('transactions.gl.to') }}</span>
          <TextInput size="md"
            v-model="toDate"
            type="date"
            class="w-44"
          />
        </div>
      </div>

      <div class="grid grid-cols-3 gap-4">
        <div class="rounded-6 border border-outline-gray-1 bg-surface-elevation-2 p-4">
          <div class="text-p-xs text-ink-gray-5">{{ t('transactions.gl.openingBalance') }}</div>
          <div class="mt-1 text-xl-semibold text-ink-gray-9">
            {{ formatMoney(gl.openingBalance) }}
          </div>
        </div>
        <div class="rounded-6 border border-outline-gray-1 bg-surface-elevation-2 p-4">
          <div class="text-p-xs text-ink-gray-5">
            {{ t('transactions.gl.closingBalance') }} {{ gl.normalBalance === 'CREDIT' ? t('transactions.gl.creditSuffix') : t('transactions.gl.debitSuffix') }}
          </div>
          <div class="mt-1 text-xl-semibold text-ink-gray-9">
            {{ formatMoney(gl.closingBalance) }}
          </div>
        </div>
        <div class="rounded-6 border border-outline-gray-1 bg-surface-elevation-2 p-4">
          <div class="text-p-xs text-ink-gray-5">{{ t('transactions.gl.normalBalance') }}</div>
          <div class="mt-1 text-xl-semibold text-ink-gray-9">
            {{ gl.normalBalance === 'CREDIT' ? t('transactions.manual.credit') : t('transactions.manual.debit') }}
          </div>
        </div>
      </div>

      <div class="rounded-6 border border-outline-gray-1 bg-surface-elevation-2 p-4">
        <div class="mb-2 text-base-medium text-ink-gray-8">
          {{ t('transactions.gl.mutations') }}
          <span v-if="fromDate || toDate" class="text-p-sm text-ink-gray-5">
            ({{ fromDate || '…' }} {{ t('transactions.gl.to') }} {{ toDate || '…' }})
          </span>
        </div>
        <p v-if="gl.entries.length === 0" class="py-6 text-center text-p-sm text-ink-gray-5">
          {{ t('transactions.gl.empty') }}
        </p>
        <ScrollArea v-else orientation="both" class="w-full" viewport-class="pb-1">
        <div class="min-w-fit">
        <List :row-height="32" :columns="columns" class="list-row-px-3">
          <ListHead>
            <ListHeaderCell>{{ t('transactions.list.journalNumber') }}</ListHeaderCell>
            <ListHeaderCell class="max-lg:hidden">{{ t('transactions.form.date') }}</ListHeaderCell>
            <ListHeaderCell class="max-lg:hidden justify-end">{{ t('transactions.manual.debit') }}</ListHeaderCell>
            <ListHeaderCell class="max-lg:hidden justify-end">{{ t('transactions.manual.credit') }}</ListHeaderCell>
            <ListHeaderCell class="justify-end">{{ t('transactions.gl.runningBalance') }}</ListHeaderCell>
          </ListHead>
          <ListRows :items="gl.entries" v-slot="{ item }">
            <ListRow :value="item.journalNumber">
              <ListCell>
                <span class="truncate text-p-sm text-ink-gray-8">{{ item.journalNumber }}</span>
              </ListCell>
              <ListCell class="max-lg:hidden">
                <span class="truncate text-p-sm text-ink-gray-5">{{ formatDate(item.transactionDate) }}</span>
              </ListCell>
              <ListCell class="max-lg:hidden justify-end">
                <span class="text-p-sm text-ink-gray-8">{{ item.debitAmount !== '0' ? formatMoney(item.debitAmount) : '' }}</span>
              </ListCell>
              <ListCell class="max-lg:hidden justify-end">
                <span class="text-p-sm text-ink-gray-8">{{ item.creditAmount !== '0' ? formatMoney(item.creditAmount) : '' }}</span>
              </ListCell>
              <ListCell class="justify-end">
                <span class="text-p-sm text-ink-gray-8">{{ formatMoney(item.runningBalance) }}</span>
              </ListCell>
            </ListRow>
          </ListRows>
        </List>
        </div>
        </ScrollArea>
      </div>
    </template>

    <ErrorMessage v-if="store.error && !gl" :message="store.error" />
  </div>
</template>
