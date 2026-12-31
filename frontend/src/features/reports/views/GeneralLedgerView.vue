<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'

import { useCoaStore } from '@/features/coa/store'
import ReportShell from '../components/ReportShell.vue'
import { buildGeneralLedger, refTypeLabel } from '../reportBuilders'
import { generalLedgerDefaults } from '../reportDefaults'
import type {
  ReportColumn,
  ReportFilterField,
  ReportPhoneLayout,
  ReportRow,
} from '../reportTypes'
import {
  useReportsStore,
  type GeneralLedgerReport,
  type ReportFilterOptions,
} from '../store'

const { t } = useI18n()
const route = useRoute()
const coa = useCoaStore()
const store = useReportsStore()

const defaults = ref(generalLedgerDefaults())
const filters = ref<Record<string, any>>({ ...defaults.value })

function applyQueryFilters() {
  const keys = [
    'from_date',
    'to_date',
    'account_id',
    'ref_type',
    'ref_name',
    'group_by',
    'include_cancelled',
    'ascending',
  ]
  const patch: Record<string, any> = {}
  for (const key of keys) {
    const value = route.query[key]
    if (typeof value === 'string' && value !== '') patch[key] = value
  }
  if (Object.keys(patch).length) {
    filters.value = { ...filters.value, ...patch }
  }
}
const initializing = ref(true)
const options = ref<ReportFilterOptions>({
  refTypes: ['TRANSACTION', 'MANUAL_JOURNAL'],
  refNames: [],
})
const report = ref<GeneralLedgerReport | null>(null)

let ready = false
let timer: ReturnType<typeof setTimeout> | null = null

const accountOptions = computed(() =>
  coa.accounts.map((account) => ({
    label: `${account.accountCode} — ${account.name}`,
    value: account.id,
  })),
)

const refTypeOptions = computed(() =>
  options.value.refTypes.map((value) => ({
    label: refTypeLabel(value),
    value,
  })),
)

const refNameOptions = computed(() => {
  const selectedType = String(filters.value.ref_type || '')
  return options.value.refNames
    .filter((item) => !selectedType || item.refType === selectedType)
    .map((item) => ({ label: item.label, value: item.value }))
})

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
    type: 'select',
    key: 'ref_type',
    label: t('reports.refType'),
    options: refTypeOptions.value,
    allowAll: true,
  },
  {
    type: 'select',
    key: 'ref_name',
    label: t('reports.refName'),
    options: refNameOptions.value,
    allowAll: true,
  },
  {
    type: 'select',
    key: 'account_id',
    label: t('reports.account'),
    options: accountOptions.value,
    allowAll: true,
  },
  {
    type: 'select',
    key: 'group_by',
    label: t('reports.groupBy'),
    options: [
      { label: t('reports.groupByNone'), value: 'none' },
      { label: t('reports.groupByAccount'), value: 'account' },
      { label: t('reports.groupByReference'), value: 'reference' },
    ],
    allowAll: false,
  },
  {
    type: 'checkbox',
    key: 'include_cancelled',
    label: t('reports.includeCancelled'),
  },
  {
    type: 'checkbox',
    key: 'ascending',
    label: t('reports.ascending'),
  },
])

const built = computed(() =>
  report.value
    ? buildGeneralLedger(report.value, {
        includeCancelled: Boolean(filters.value.include_cancelled),
      })
    : null,
)
const columns = computed<ReportColumn[]>(() => built.value?.columns ?? [])
const rows = computed<ReportRow[]>(() => built.value?.rows ?? [])
const phoneLayout = computed<ReportPhoneLayout>(
  () =>
    built.value?.phoneLayout ?? {
      type: 'entries',
      titleKey: 'account',
      dateKey: 'date',
      metaKeys: ['refName', 'refType'],
      debitKey: 'debit',
      creditKey: 'credit',
      balanceKey: 'balance',
    },
)
const entryCount = computed(
  () =>
    built.value?.entryCount ??
    report.value?.entryCount ??
    0,
)

async function load() {
  const data = await store.generalLedger({ ...filters.value })
  if (data) report.value = data
}

function scheduleLoad() {
  if (!ready) return
  if (timer) clearTimeout(timer)
  timer = setTimeout(load, 300)
}

watch(
  filters,
  () => {
    const selectedName = String(filters.value.ref_name || '')
    if (selectedName && filters.value.ref_type) {
      const match = options.value.refNames.find(
        (item) => item.value === selectedName,
      )
      if (match && match.refType !== filters.value.ref_type) {
        filters.value = { ...filters.value, ref_name: '' }
        return
      }
    }
    scheduleLoad()
  },
  { deep: true },
)

onMounted(async () => {
  try {
    const [, opts] = await Promise.all([
      coa.fetchAccounts(),
      store.filterOptions(),
    ])
    if (opts) options.value = opts
    applyQueryFilters()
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
    :title="t('reports.generalLedger')"
    report-key="general-ledger"
    :columns="columns"
    :rows="rows"
    :loading="store.loading || initializing"
    :error="store.error"
    :filter-fields="filterFields"
    :defaults="defaults"
    :phone-layout="phoneLayout"
    :entry-count="entryCount"
    use-pagination
    :empty-text="t('reports.emptyGeneralLedger')"
  />
</template>
