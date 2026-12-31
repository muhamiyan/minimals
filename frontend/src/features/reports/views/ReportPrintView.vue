<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import { Button, Spinner } from 'frappe-ui'

import PrintSheet from '@/shared/components/PrintSheet.vue'
import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import { brand } from '@/shared/brand'
import { formatDate } from '@/shared/format'
import { useSettingsStore } from '@/features/settings/store'
import {
  buildBalanceSheet,
  buildGeneralLedger,
  buildProfitLossStatement,
  buildTrialBalance,
} from '../reportBuilders'
import { A4_LANDSCAPE, buildReportPrintDocument } from '../reportPrint'
import type { ReportColumn, ReportRow } from '../reportTypes'
import { useReportsStore } from '../store'

const { t } = useI18n()
const route = useRoute()
const settings = useSettingsStore()
const store = useReportsStore()

const loading = ref(true)
const columns = ref<ReportColumn[]>([])
const rows = ref<ReportRow[]>([])
const reportTitle = ref('')
const periodText = ref('')
const preview = ref<HTMLElement | null>(null)
const sheet = ref<InstanceType<typeof PrintSheet> | null>(null)
const scale = ref(1)

const reportKey = computed(() => String(route.params.report))

const documentHtml = computed(() => {
  if (!columns.value.length) return ''
  return buildReportPrintDocument(
    reportTitle.value,
    periodText.value,
    columns.value,
    rows.value,
    settings.printProfile ?? settings.config,
    brand.logoUrl || undefined,
    A4_LANDSCAPE,
  )
})

function queryParams(): Record<string, string> {
  const params: Record<string, string> = {}
  for (const [key, value] of Object.entries(route.query)) {
    if (typeof value === 'string' && value !== '') params[key] = value
  }
  return params
}

function periodLabel(from?: string, to?: string) {
  return [from ? formatDate(from) : '', to ? formatDate(to) : '']
    .filter(Boolean)
    .join(' – ')
}

async function loadReport() {
  const key = reportKey.value
  const params = queryParams()
  if (key === 'general-ledger') {
    reportTitle.value = t('reports.generalLedger')
    const data = await store.generalLedger(params)
    if (data) {
      const built = buildGeneralLedger(data, {
        includeCancelled: params.include_cancelled === 'true',
      })
      columns.value = built.columns
      rows.value = built.rows
      periodText.value = periodLabel(data.fromDate, data.toDate)
    }
    return
  }
  if (key === 'profit-loss') {
    reportTitle.value = t('reports.profitLoss')
    const data = await store.profitLossStatement(params)
    if (data) {
      const built = buildProfitLossStatement(data)
      columns.value = built.columns
      rows.value = built.rows
      periodText.value = periodLabel(data.fromDate, data.toDate)
    }
    return
  }
  if (key === 'balance-sheet') {
    reportTitle.value = t('reports.balanceSheet')
    const data = await store.balanceSheet(params)
    if (data) {
      const built = buildBalanceSheet(data)
      columns.value = built.columns
      rows.value = built.rows
      periodText.value = periodLabel(data.fromDate, data.toDate)
    }
    return
  }
  if (key === 'trial-balance') {
    reportTitle.value = t('reports.trialBalance')
    const data = await store.trialBalance(params)
    if (data) {
      const built = buildTrialBalance(data)
      columns.value = built.columns
      rows.value = built.rows
      periodText.value = periodLabel(data.fromDate, data.toDate)
    }
  }
}

function updateScale() {
  const available = preview.value?.clientWidth ?? 0
  if (available <= 0) return
  const pageWidthPx = A4_LANDSCAPE.width * 37.7952755906
  scale.value = Math.max(Math.min((available - 32) / pageWidthPx, 1), 0.1)
}

function onPrint() {
  sheet.value?.print()
}

onMounted(async () => {
  try {
    await Promise.all([
      loadReport(),
      settings.fetchPrintProfile(),
    ])
  } finally {
    loading.value = false
  }
  await nextTick()
  updateScale()
  window.addEventListener('resize', updateScale)
})

onUnmounted(() => {
  window.removeEventListener('resize', updateScale)
})
</script>

<template>
  <AppPageHeader
    :title="reportTitle || t('reports.printReport')"
    :mobile-title="reportTitle || t('reports.printReport')"
  >
    <template #actions>
      <Button
        variant="solid"
        theme="gray"
        :label="t('reports.print')"
        :disabled="!documentHtml"
        @click="onPrint"
      />
    </template>
    <template #suffix>
      <Button
        variant="ghost"
        theme="gray"
        icon="lucide-printer"
        :label="t('reports.print')"
        :tooltip="t('reports.print')"
        :disabled="!documentHtml"
        @click="onPrint"
      />
    </template>
  </AppPageHeader>

  <div v-if="loading" class="flex justify-center py-10">
    <Spinner />
  </div>
  <div v-else-if="!documentHtml" class="mx-auto max-w-md px-5 py-16 text-center">
    <span class="lucide-printer mx-auto size-8 text-ink-gray-4" aria-hidden="true" />
    <p class="mt-2 text-p-sm text-ink-gray-5">
      {{ store.error || t('reports.notFound') }}
    </p>
  </div>
  <div
    v-else
    ref="preview"
    class="flex flex-1 justify-center overflow-auto bg-surface-gray-1 p-4 pb-10"
  >
    <PrintSheet
      ref="sheet"
      :document="documentHtml"
      :width="A4_LANDSCAPE.width"
      :height="A4_LANDSCAPE.height"
      :scale="scale"
      class="shrink-0 border border-outline-gray-1 shadow-sm"
    />
  </div>
</template>
