<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button, Checkbox, Dialog, Select } from 'frappe-ui'

export interface ExportColumn {
  key: string
  label: string
}

const props = defineProps<{
  rows: unknown[]
  columns: ExportColumn[]
  filename?: string
  title?: string
}>()

const emit = defineEmits<{
  exported: [format: string, count: number]
}>()

const open = defineModel<boolean>('open', { default: false })
const { t } = useI18n()

const format = ref<'csv' | 'json'>('csv')
const selected = ref<Record<string, boolean>>({})

watch(
  () => props.columns,
  (columns) => {
    const next: Record<string, boolean> = {}
    for (const column of columns) next[column.key] = selected.value[column.key] ?? true
    selected.value = next
  },
  { immediate: true },
)

const formatOptions = [
  { label: 'CSV', value: 'csv' },
  { label: 'JSON', value: 'json' },
]

const chosenColumns = computed(() =>
  props.columns.filter((column) => selected.value[column.key]),
)

function read(row: unknown, key: string): unknown {
  return (row as Record<string, unknown>)[key]
}

function cell(value: unknown): string {
  const text =
    value == null
      ? ''
      : Array.isArray(value)
        ? value.join('; ')
        : String(value)
  return /[",\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text
}

function download(content: string, filename: string, mime: string): void {
  const url = URL.createObjectURL(new Blob([content], { type: mime }))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  URL.revokeObjectURL(url)
}

function exportData(): void {
  const columns = chosenColumns.value
  const date = new Date().toISOString().slice(0, 10)
  const base = `${props.filename ?? 'export'}_${date}`

  if (format.value === 'json') {
    const rows = props.rows.map((row) =>
      Object.fromEntries(
        columns.map((column) => [column.key, read(row, column.key) ?? null]),
      ),
    )
    download(JSON.stringify(rows, null, 2), `${base}.json`, 'application/json')
  } else {
    const header = columns.map((column) => cell(column.label)).join(',')
    const body = props.rows
      .map((row) => columns.map((column) => cell(read(row, column.key))).join(','))
      .join('\r\n')
    download(`${header}\r\n${body}`, `${base}.csv`, 'text/csv;charset=utf-8')
  }

  emit('exported', format.value, props.rows.length)
  open.value = false
}
</script>

<template>
  <Dialog v-model:open="open" :title="title ?? t('shared.export')" size="2xl">
    <div class="space-y-5">
      <div class="flex flex-wrap items-end gap-4">
        <Select size="md"
          :label="t('shared.exportFormat')"
          :model-value="format"
          :options="formatOptions"
          class="w-40"
          @update:model-value="(value) => (format = value === 'json' ? 'json' : 'csv')"
        />
        <p class="pb-1 text-p-sm text-ink-gray-5">
          {{ t('shared.exportRows', { n: rows.length }) }}
        </p>
      </div>

      <div>
        <p class="text-sm font-medium text-ink-gray-8">
          {{ t('shared.exportColumns') }}
        </p>
        <div class="mt-2 grid grid-cols-2 gap-x-6 gap-y-2 sm:grid-cols-3">
          <Checkbox size="md"
            v-for="column in columns"
            :key="column.key"
            v-model="selected[column.key]"
            :label="column.label"
          />
        </div>
      </div>
    </div>

    <template #actions>
      <div class="flex w-full items-center justify-between gap-3">
        <p class="text-p-sm text-ink-gray-5">
          {{ t('shared.exportSelected', { n: chosenColumns.length }) }}
        </p>
        <Button
          variant="solid"
          theme="gray"
          icon-left="lucide-download"
          :label="t('shared.export')"
          :disabled="!rows.length || !chosenColumns.length"
          @click="exportData"
        />
      </div>
    </template>
  </Dialog>
</template>
