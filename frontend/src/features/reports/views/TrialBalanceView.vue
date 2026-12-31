<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import { useSettingsStore } from '@/features/settings/store'
import ReportShell from '../components/ReportShell.vue'
import { buildTrialBalance } from '../reportBuilders'
import { trialBalanceDefaults } from '../reportDefaults'
import type {
  ReportColumn,
  ReportFilterField,
  ReportPhoneLayout,
  ReportRow,
} from '../reportTypes'
import { useReportsStore, type TrialBalanceReport } from '../store'

const { t } = useI18n()
const settings = useSettingsStore()
const store = useReportsStore()

const defaults = ref(trialBalanceDefaults())
const filters = ref<Record<string, any>>({ ...defaults.value })
const initializing = ref(true)
const report = ref<TrialBalanceReport | null>(null)

let ready = false
let timer: ReturnType<typeof setTimeout> | null = null

const filterFields = computed<ReportFilterField[]>(() => [
  {
    type: 'dateRange',
    key: 'dateRange',
    fromKey: 'from_date',
    toKey: 'to_date',
    label: t('reports.dateRange'),
    required: true,
  },
  {
    type: 'checkbox',
    key: 'hide_group_amounts',
    label: t('reports.hideGroupAmounts'),
  },
])

const built = computed(() =>
  report.value ? buildTrialBalance(report.value) : null,
)
const columns = computed<ReportColumn[]>(() => built.value?.columns ?? [])
const rows = computed<ReportRow[]>(() => built.value?.rows ?? [])
const phoneLayout = computed<ReportPhoneLayout>(
  () =>
    built.value?.phoneLayout ?? {
      type: 'tree',
      labelKey: 'account',
      values: [],
      scroll: true,
    },
)

async function load() {
  const data = await store.trialBalance({ ...filters.value })
  if (data) report.value = data
}

function scheduleLoad() {
  if (!ready) return
  if (timer) clearTimeout(timer)
  timer = setTimeout(load, 300)
}

watch(filters, scheduleLoad, { deep: true })

onMounted(async () => {
  try {
    await settings.fetchFiscalSettings()
    defaults.value = trialBalanceDefaults(settings.fiscalPeriodOptions)
    filters.value = { ...defaults.value }
    await load()
  } finally {
    initializing.value = false
    ready = true
  }
})
</script>

<template>
  <ReportShell
    v-model:filters="filters"
    :title="t('reports.trialBalance')"
    report-key="trial-balance"
    :columns="columns"
    :rows="rows"
    :loading="store.loading || initializing"
    :error="store.error"
    :filter-fields="filterFields"
    :defaults="defaults"
    :phone-layout="phoneLayout"
    :empty-text="t('reports.emptyStatement')"
  />
</template>
