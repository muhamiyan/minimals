<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

import { useSettingsStore } from '@/features/settings/store'
import ReportShell from '../components/ReportShell.vue'
import { buildProfitLossStatement } from '../reportBuilders'
import { statementDefaults } from '../reportDefaults'
import type {
  ReportColumn,
  ReportFilterField,
  ReportPhoneLayout,
  ReportRow,
} from '../reportTypes'
import { useReportsStore, type StatementReport } from '../store'

const { t } = useI18n()
const settings = useSettingsStore()
const store = useReportsStore()

const defaults = ref(statementDefaults())
const filters = ref<Record<string, any>>({ ...defaults.value })
const initializing = ref(true)
const report = ref<StatementReport | null>(null)

let ready = false
let timer: ReturnType<typeof setTimeout> | null = null

const filterFields = computed<ReportFilterField[]>(() => {
  const fields: ReportFilterField[] = [
    {
      type: 'tabs',
      key: 'periodicity',
      label: t('reports.periodicity'),
      options: [
        { label: t('reports.monthly'), value: 'monthly' },
        { label: t('reports.quarterly'), value: 'quarterly' },
        { label: t('reports.halfYearly'), value: 'half_yearly' },
        { label: t('reports.yearly'), value: 'yearly' },
      ],
    },
    {
      type: 'select',
      key: 'based_on',
      label: t('reports.basedOn'),
      options: [
        { label: t('reports.basedOnFiscalYear'), value: 'fiscal_year' },
        { label: t('reports.basedOnUntilDate'), value: 'until_date' },
      ],
      allowAll: false,
    },
  ]
  if (filters.value.based_on === 'fiscal_year') {
    fields.push(
      { type: 'int', key: 'from_year', label: t('reports.fromYear'), min: 2000 },
      { type: 'int', key: 'to_year', label: t('reports.toYear'), min: 2000 },
    )
  } else {
    fields.push(
      {
        type: 'date',
        key: 'to_date',
        label: t('reports.toDate'),
        required: true,
      },
      { type: 'int', key: 'count', label: t('reports.numberOfPeriods'), min: 1 },
    )
  }
  fields.push(
    {
      type: 'checkbox',
      key: 'consolidate_columns',
      label: t('reports.consolidateColumns'),
    },
    {
      type: 'checkbox',
      key: 'hide_group_amounts',
      label: t('reports.hideGroupAmounts'),
    },
  )
  return fields
})

const built = computed(() =>
  report.value ? buildProfitLossStatement(report.value) : null,
)
const columns = computed<ReportColumn[]>(() => built.value?.columns ?? [])
const rows = computed<ReportRow[]>(() => built.value?.rows ?? [])
const phoneLayout = computed<ReportPhoneLayout>(
  () =>
    built.value?.phoneLayout ?? {
      type: 'tree',
      labelKey: 'account',
      values: [],
      selectableColumns: [],
    },
)

async function load() {
  const data = await store.profitLossStatement({ ...filters.value })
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
    defaults.value = statementDefaults(settings.fiscalPeriodOptions)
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
    :title="t('reports.profitLoss')"
    report-key="profit-loss"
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
