<template>
  <component
    :is="scroll ? ScrollArea : 'div'"
    v-bind="scroll ? { orientation: 'both', class: 'min-h-0 flex-1' } : {}"
  >
    <div
      class="grid gap-x-4"
      :class="{ 'w-max min-w-full pb-12': scroll }"
      :style="{ gridTemplateColumns }"
    >
      <div
        class="sticky top-0 z-10 col-span-full grid grid-cols-subgrid border-b border-outline-gray-1 bg-surface-base px-4 py-2 text-xs-medium text-ink-gray-5"
      >
        <span class="truncate">{{ labelHeader }}</span>
        <span
          v-for="value in values"
          :key="value.key"
          class="truncate text-end"
        >
          {{ value.label }}
        </span>
      </div>

      <button
        v-for="row in visibleRows"
        :key="row.id"
        type="button"
        class="col-span-full grid grid-cols-subgrid items-center border-b border-outline-gray-1 px-4 text-start tabular-nums enabled:active:bg-surface-gray-2"
        :class="rowClass(row)"
        :aria-expanded="row.isGroup ? !collapsed.has(row.id) : undefined"
        :disabled="!row.isGroup && row.isSummary"
        @click="onClick(row)"
      >
        <span
          class="flex min-w-0 items-center gap-1.5"
          :style="{ paddingInlineStart: `${(row.level ?? 0) * 16}px` }"
        >
          <span
            v-if="row.isGroup"
            class="lucide-chevron-right size-4 shrink-0 text-ink-gray-5"
            :class="{ 'rotate-90': !collapsed.has(row.id) }"
            aria-hidden="true"
          />
          <span class="min-w-0 break-words">{{ labelFor(row) }}</span>
        </span>
        <span
          v-for="value in values"
          :key="value.key"
          class="whitespace-nowrap text-end"
          :class="valueClass(row, value.key)"
        >
          {{ cellValue(row, value.key) }}
        </span>
      </button>
    </div>
  </component>
</template>

<script setup lang="ts">
import { ScrollArea } from 'frappe-ui'
import { computed, ref, watch } from 'vue'
import type {
  ReportColumn,
  ReportPhoneValueColumn,
  ReportRow,
} from '../reportTypes'

const props = withDefaults(
  defineProps<{
    columns: ReportColumn[]
    rows: ReportRow[]
    labelKey: string
    values: ReportPhoneValueColumn[]
    labelHeader: string
    scroll?: boolean
  }>(),
  { scroll: false },
)
const emit = defineEmits<{ select: [row: ReportRow] }>()

const collapsed = ref(new Set<string>())
const indexes = computed(() =>
  Object.fromEntries(props.columns.map((column, index) => [column.key, index])),
)

watch(
  () => props.rows,
  () => {
    collapsed.value = new Set()
  },
)

const visibleRows = computed(() => {
  const out: ReportRow[] = []
  let hiddenLevel: number | null = null
  for (const row of props.rows) {
    if (row.isEmpty) continue
    if (hiddenLevel !== null && (row.level ?? 0) > hiddenLevel) continue
    hiddenLevel = null
    out.push(row)
    if (row.isGroup && collapsed.value.has(row.id)) {
      hiddenLevel = row.level ?? 0
    }
  }
  return out
})

const gridTemplateColumns = computed(() =>
  [
    props.scroll ? 'minmax(max-content, 1fr)' : 'minmax(0, 1fr)',
    ...props.values.map((value) => `minmax(${value.width ?? 96}px, max-content)`),
  ].join(' '),
)

function cell(row: ReportRow, key: string) {
  const index = indexes.value[key]
  return index === undefined ? undefined : row.cells[index]
}

function labelFor(row: ReportRow) {
  return cell(row, props.labelKey)?.value ?? ''
}

function cellValue(row: ReportRow, key: string) {
  return cell(row, key)?.value ?? ''
}

function valueClass(row: ReportRow, key: string) {
  const current = cell(row, key)
  if (current?.color === 'red') return 'text-ink-red-5'
  if (current?.color === 'green') return 'text-ink-green-5'
  if (!current?.value || current.rawValue === 0 || current.rawValue === '0') {
    return 'text-ink-gray-4'
  }
  return row.isGroup ? 'text-ink-gray-7' : 'text-ink-gray-8'
}

function rowClass(row: ReportRow) {
  if (row.isGroup) return 'min-h-12 py-2 text-md-semibold text-ink-gray-8'
  if (row.isSummary) {
    return row.isTotal
      ? 'min-h-13 bg-surface-gray-1 text-md-semibold text-ink-gray-8'
      : 'min-h-12 bg-surface-gray-1 text-md-medium text-ink-gray-8'
  }
  return 'min-h-11 py-2 text-base text-ink-gray-7 enabled:cursor-pointer'
}

function onClick(row: ReportRow) {
  if (row.isGroup) {
    const next = new Set(collapsed.value)
    if (next.has(row.id)) next.delete(row.id)
    else next.add(row.id)
    collapsed.value = next
    return
  }
  if (!row.isSummary) emit('select', row)
}
</script>
