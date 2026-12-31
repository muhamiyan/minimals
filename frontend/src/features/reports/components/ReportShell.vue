<template>
  <div class="flex h-full min-h-0 flex-col overflow-hidden bg-surface-base">
    <AppPageHeader :title="title">
      <template #actions>
        <Dropdown
          :options="exportOptions"
          align="end"
          :button="{
            label: t('shared.export'),
            variant: 'solid',
            theme: 'gray',
          }"
        />
        <Button
          variant="subtle"
          theme="gray"
          icon="lucide-printer"
          :label="t('reports.print')"
          :tooltip="t('reports.print')"
          @click="openPrintView"
        />
      </template>
      <template #suffix>
        <Button
          variant="ghost"
          theme="gray"
          icon="lucide-printer"
          :label="t('reports.print')"
          :tooltip="t('reports.print')"
          @click="openPrintView"
        />
      </template>
    </AppPageHeader>

    <!-- Desktop filters -->
    <div
      v-if="isDesktop && filterFields.length"
      role="group"
      :aria-label="t('reports.filters')"
      class="flex flex-wrap items-center gap-2 px-3 pb-3 pt-5 sm:px-5"
    >
      <template v-for="field in filterFields" :key="field.key">
        <DateRangePicker
          v-if="field.type === 'dateRange'"
          class="w-64"
          size="md"
          variant="outline"
          dual-pane
          :format="datePickerFormat"
          :model-value="rangeValue(field.fromKey, field.toKey)"
          :placeholder="field.label"
          :required="field.required"
          @update:model-value="(range: any) => setRange(field.fromKey, field.toKey, range)"
        >
          <template #prefix>
            <span
              class="lucide-calendar-range size-4 text-ink-gray-5"
              aria-hidden="true"
            />
          </template>
        </DateRangePicker>
        <ReportSelectPill
          v-else-if="field.type === 'select'"
          :label="field.label"
          :model-value="filters[field.key] ?? ''"
          :options="field.options"
          :allow-all="field.allowAll !== false"
          @update:model-value="(value) => setFilter(field.key, value)"
        />
        <DatePicker
          v-else-if="field.type === 'date'"
          class="w-44"
          size="md"
          variant="outline"
          :format="datePickerFormat"
          :model-value="filters[field.key] ?? ''"
          :placeholder="field.label"
          :required="field.required"
          @update:model-value="(value: any) => setFilter(field.key, value ?? '')"
        />
        <label
          v-else-if="field.type === 'int'"
          class="inline-flex items-center gap-2 text-base text-ink-gray-5"
        >
          <span>{{ field.label }}</span>
          <TextInput
            :model-value="filters[field.key] ?? ''"
            type="number"
            size="md"
            variant="outline"
            class="w-24"
            :min="field.min"
            :aria-label="field.label"
            @update:model-value="(value: any) => setFilter(field.key, value)"
          />
        </label>
        <TabButtons
          v-else-if="field.type === 'tabs'"
          :model-value="filters[field.key] ?? ''"
          :options="field.options"
          :aria-label="field.label"
          @update:model-value="(value) => setFilter(field.key, value)"
        />
        <Checkbox size="md"
          v-else-if="field.type === 'checkbox'"
          :model-value="Boolean(filters[field.key])"
          :label="field.label"
          @update:model-value="(value) => setFilter(field.key, Boolean(value))"
        />
      </template>
    </div>

    <div class="flex min-h-0 flex-1 flex-col overflow-hidden">
      <ErrorMessage
        v-if="error"
        :message="error"
        class="mx-3 mb-2 sm:mx-5"
      />

      <template v-if="isDesktop">
        <ReportDesktopTable
          :report-key="reportKey"
          :columns="columns"
          :rows="rows"
          :loading="loading"
          :empty-text="emptyText"
          :use-pagination="usePagination"
          :entry-count="entryCount"
          @open="onOpenRow"
          @select="onSelectRow"
        />
      </template>

      <template v-else>
        <div
          class="sticky top-0 z-20 flex h-14 shrink-0 items-center gap-2 overflow-x-auto border-b border-outline-gray-1 bg-surface-base px-4 [scrollbar-width:none] *:shrink-0"
        >
          <Button
            icon-left="lucide-list-filter"
            :label="changedCount ? t('reports.filtersWithCount', { n: changedCount }) : t('reports.filters')"
            @click="filtersOpen = true"
          />
          <Button
            v-if="columnChoices.length > 1 && hasMobileRows"
            icon-right="lucide-chevron-down"
            @click="columnsOpen = true"
          >
            <span class="text-ink-gray-5">{{ t('reports.column') }}</span>
            {{ selectedColumnLabel }}
          </Button>
          <template v-for="chip in changedChips" :key="chip.key">
            <Button :label="chip.label" @click="resetChip(chip)">
              <span class="text-ink-gray-5">{{ chip.title }}</span>
              {{ chip.label }}
              <template #suffix>
                <span class="lucide-x size-4 text-ink-gray-5" aria-hidden="true" />
              </template>
            </Button>
          </template>
        </div>

        <div class="min-h-0 flex-1 overflow-y-auto">
          <div v-if="loading" class="flex justify-center py-10">
            <Spinner />
          </div>
          <template v-else-if="hasMobileRows">
            <ReportMobileTree
              v-if="phoneLayout.type === 'tree'"
              :columns="columns"
              :rows="rows"
              :label-key="phoneLayout.labelKey"
              :label-header="columnLabel(phoneLayout.labelKey)"
              :values="selectedTreeValues"
              :scroll="phoneLayout.scroll"
              @select="onSelectRow"
            />
            <ReportMobileEntries
              v-else
              :columns="columns"
              :rows="rows"
              :layout="phoneLayout"
              @select="onSelectRow"
            />
          </template>
          <p v-else class="px-4 py-10 text-center text-p-sm text-ink-gray-4">
            {{ emptyText }}
          </p>
        </div>
      </template>
    </div>

    <ReportMobileFiltersSheet
      v-if="!isDesktop"
      v-model:open="filtersOpen"
      :fields="filterFields"
      :filters="filters"
      :defaults="defaults"
      @apply="onMobileFiltersApply"
    />

    <BottomSheet
      v-if="!isDesktop"
      v-model:open="columnsOpen"
      :title="t('reports.column')"
    >
      <div class="flex flex-col px-2 pb-[max(env(safe-area-inset-bottom),1rem)]">
        <button
          v-for="option in columnChoices"
          :key="option.key"
          type="button"
          class="flex min-h-11 items-center justify-between gap-3 rounded-4 px-3 text-start text-base text-ink-gray-8 hover:bg-surface-gray-2"
          @click="chooseColumn(option.key)"
        >
          <span class="truncate">{{ option.label }}</span>
          <span
            v-if="option.key === selectedColumnKey"
            class="lucide-check size-4 text-ink-gray-7"
            aria-hidden="true"
          />
        </button>
      </div>
    </BottomSheet>

    <ReportRowDetailSheet
      v-if="!isDesktop"
      v-model:open="detailOpen"
      :title="detailTitle"
      :columns="columns"
      :row="selectedRow"
      @open-transaction="openTransaction"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import {
  BottomSheet,
  Button,
  Checkbox,
  DatePicker,
  DateRangePicker,
  Dropdown,
  ErrorMessage,
  Spinner,
  TabButtons,
  TextInput,
} from 'frappe-ui'

import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import { datePickerFormat } from '@/shared/format'
import { useMediaQuery } from '@/shared/composables/useMediaQuery'

import ReportDesktopTable from './ReportDesktopTable.vue'
import ReportMobileEntries from './ReportMobileEntries.vue'
import ReportMobileFiltersSheet from './ReportMobileFiltersSheet.vue'
import ReportMobileTree from './ReportMobileTree.vue'
import ReportRowDetailSheet from './ReportRowDetailSheet.vue'
import ReportSelectPill from './ReportSelectPill.vue'
import type {
  ReportColumn,
  ReportFilterField,
  ReportPhoneLayout,
  ReportPhoneValueColumn,
  ReportRow,
} from '../reportTypes'

const props = withDefaults(
  defineProps<{
    title: string
    reportKey: string
    columns: ReportColumn[]
    rows: ReportRow[]
    loading?: boolean
    error?: string
    filterFields?: ReportFilterField[]
    defaults?: Record<string, any>
    phoneLayout: ReportPhoneLayout
    usePagination?: boolean
    entryCount?: number
    emptyText: string
  }>(),
  {
    loading: false,
    error: '',
    filterFields: () => [],
    defaults: () => ({}),
    usePagination: false,
    entryCount: 0,
  },
)

const filters = defineModel<Record<string, any>>('filters', { required: true })
const { t } = useI18n()
const router = useRouter()
const isDesktop = useMediaQuery('(min-width: 640px)')

const filtersOpen = ref(false)
const columnsOpen = ref(false)
const detailOpen = ref(false)
const selectedRow = ref<ReportRow | null>(null)
const selectedColumnKey = ref('')

const exportOptions = computed(() => [
  { label: t('reports.exportCsv'), onClick: () => exportReport('csv') },
  { label: t('reports.exportJson'), onClick: () => exportReport('json') },
])

function columnForKey(key: string) {
  return props.columns.find((column) => column.key === key)
}

function columnLabel(key: string) {
  return columnForKey(key)?.label ?? key
}

const columnChoices = computed<ReportPhoneValueColumn[]>(() =>
  props.phoneLayout.type === 'tree'
    ? props.phoneLayout.selectableColumns ?? []
    : [],
)

const selectedTreeValues = computed<ReportPhoneValueColumn[]>(() => {
  if (props.phoneLayout.type !== 'tree') return []
  if (!columnChoices.value.length) return props.phoneLayout.values
  return [
    columnChoices.value.find(
      (option) => option.key === selectedColumnKey.value,
    ) ?? columnChoices.value[0],
  ]
})

const selectedColumnLabel = computed(
  () => selectedTreeValues.value[0]?.label ?? '',
)

watch(
  columnChoices,
  (choices) => {
    if (
      choices.length &&
      !choices.some((choice) => choice.key === selectedColumnKey.value)
    ) {
      selectedColumnKey.value = choices[0].key
    }
  },
  { immediate: true },
)

function chooseColumn(key: string) {
  selectedColumnKey.value = key
  columnsOpen.value = false
}

function rangeValue(fromKey: string, toKey: string): [string, string] | [] {
  const from = filters.value[fromKey]
  const to = filters.value[toKey]
  return from && to ? [String(from), String(to)] : []
}

function setRange(fromKey: string, toKey: string, range: any) {
  filters.value = {
    ...filters.value,
    [fromKey]: range?.[0] ?? '',
    [toKey]: range?.[1] ?? '',
  }
}

function setFilter(key: string, value: any) {
  filters.value = { ...filters.value, [key]: value }
}

function onMobileFiltersApply(next: Record<string, any>) {
  filters.value = next
}

function sameValue(a: any, b: any) {
  const normalize = (value: any) =>
    value === null || value === undefined || value === '' ? '' : value
  return normalize(a) === normalize(b)
}

function fieldChanged(field: ReportFilterField) {
  if (field.type === 'dateRange') {
    return (
      !sameValue(filters.value[field.fromKey], props.defaults[field.fromKey]) ||
      !sameValue(filters.value[field.toKey], props.defaults[field.toKey])
    )
  }
  return !sameValue(filters.value[field.key], props.defaults[field.key])
}

const changedFields = computed(() =>
  props.filterFields.filter(fieldChanged),
)

const changedCount = computed(() => changedFields.value.length)

const changedChips = computed(() =>
  changedFields.value.map((field) => {
    if (field.type === 'dateRange') {
      return {
        key: field.key,
        title: field.label,
        label: `${filters.value[field.fromKey] ?? ''} – ${filters.value[field.toKey] ?? ''}`,
        field,
      }
    }
    if (field.type === 'select' || field.type === 'tabs') {
      const option = field.options.find(
        (item) => item.value === String(filters.value[field.key] ?? ''),
      )
      return {
        key: field.key,
        title: field.label,
        label: option?.label ?? String(filters.value[field.key] ?? ''),
        field,
      }
    }
    if (field.type === 'checkbox') {
      return {
        key: field.key,
        title: field.label,
        label: filters.value[field.key] ? t('reports.yes') : t('reports.no'),
        field,
      }
    }
    return {
      key: field.key,
      title: field.label,
      label: String(filters.value[field.key] ?? ''),
      field,
    }
  }),
)

function resetChip(chip: { field: ReportFilterField }) {
  const field = chip.field
  if (field.type === 'dateRange') {
    filters.value = {
      ...filters.value,
      [field.fromKey]: props.defaults[field.fromKey] ?? '',
      [field.toKey]: props.defaults[field.toKey] ?? '',
    }
  } else {
    filters.value = {
      ...filters.value,
      [field.key]: props.defaults[field.key] ?? '',
    }
  }
}

const hasMobileRows = computed(() =>
  props.rows.some((row) => !row.isEmpty),
)

function onOpenRow(row: ReportRow) {
  if (row.transactionId) openTransaction(row.transactionId)
}

function onSelectRow(row: ReportRow) {
  if (isDesktop.value) return
  selectedRow.value = row
  detailOpen.value = true
}

function openTransaction(transactionId: string) {
  void router.push({
    name: 'TransactionDetail',
    params: { id: transactionId },
  })
}

const detailTitle = computed(() => {
  const row = selectedRow.value
  if (!row) return ''
  const layout = props.phoneLayout
  if (layout.type === 'tree') {
    const index = props.columns.findIndex(
      (column) => column.key === layout.labelKey,
    )
    return index >= 0 ? row.cells[index]?.value ?? '' : ''
  }
  const titleIndex = props.columns.findIndex(
    (column) => column.key === layout.titleKey,
  )
  return titleIndex >= 0 ? row.cells[titleIndex]?.value ?? '' : ''
})

function openPrintView() {
  const query: Record<string, string> = {}
  for (const [key, value] of Object.entries(filters.value)) {
    if (value === null || value === undefined || value === '') continue
    query[key] = String(value)
  }
  void router.push({
    name: 'ReportPrint',
    params: { report: props.reportKey },
    query,
  })
}

function download(content: string, filename: string, mime: string) {
  const url = URL.createObjectURL(new Blob([content], { type: mime }))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  URL.revokeObjectURL(url)
}

function csvCell(value: unknown) {
  const text = value == null ? '' : String(value)
  return /[",\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text
}

function exportReport(format: 'csv' | 'json') {
  const date = new Date().toISOString().slice(0, 10)
  const base = `${props.reportKey}_${date}`
  if (format === 'json') {
    const data = props.rows
      .filter((row) => !row.isEmpty)
      .map((row) =>
        Object.fromEntries(
          props.columns.map((column, index) => [
            column.key,
            row.cells[index]?.value ?? null,
          ]),
        ),
      )
    download(JSON.stringify(data, null, 2), `${base}.json`, 'application/json')
    return
  }
  const header = props.columns.map((column) => csvCell(column.label)).join(',')
  const body = props.rows
    .filter((row) => !row.isEmpty)
    .map((row) =>
      props.columns
        .map((_column, index) => csvCell(row.cells[index]?.value ?? ''))
        .join(','),
    )
    .join('\r\n')
  download(`${header}\r\n${body}`, `${base}.csv`, 'text/csv;charset=utf-8')
}
</script>
