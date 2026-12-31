<template>
  <div class="flex min-h-0 flex-1 flex-col overflow-hidden">
    <div v-if="loading" class="flex flex-1 items-center justify-center py-10">
      <Spinner />
    </div>
    <FrappeScrollArea
      v-else-if="dataSlice.length"
      orientation="both"
      class="min-h-0 flex-1"
      viewport-class="px-3 pb-10 sm:px-5"
    >
      <div style="min-width: fit-content">
        <List
          ref="listEl"
          :columns="listColumns"
          :row-height="40"
          divider="full"
          class="-mx-3 text-base tabular-nums list-gap-4 list-row-px-3"
        >
          <ListHeader class="h-8 sticky top-0 z-10 min-w-max bg-surface-base">
            <ReportColumnHeader
              v-for="(column, index) in columns"
              :key="column.key"
              :ref="(header: any) => (columnHeaders[column.key] = header)"
              :label="column.label"
              :width="columnWidths.get(column)"
              :class="alignmentClass(column)"
              @resize="columnWidths.set(column.key, $event)"
              @commit="columnWidths.set(column.key, $event, true)"
              @fit="fitColumn(column, index)"
            />
          </ListHeader>

          <ListRows :items="dataSlice" v-slot="{ item: row, index }">
            <ListRow
              :value="row.id"
              :class="rowClass(row)"
              :on-click="rowClick(row)"
            >
              <ListCell
                v-for="(cell, cellIndex) in row.cells"
                :key="`${cellIndex}-${index}`"
                class="min-w-0"
                :class="cellClass(cell, row)"
                :style="indentStyle(cell)"
              >
                <ReportOverflowText :value="cell.value" />
              </ListCell>
            </ListRow>
          </ListRows>
        </List>
      </div>
    </FrappeScrollArea>
    <p
      v-else
      class="px-3 py-10 text-center text-p-sm text-ink-gray-4 sm:px-5"
    >
      {{ emptyText }}
    </p>

    <div v-if="usePagination" class="mt-auto flex-shrink-0 border-t border-outline-gray-1">
      <ListPaginator
        :total="entryCount ?? 0"
        :page="page"
        :per-page="perPage"
        @update:page="page = $event"
        @update:per-page="onPerPage"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Spinner } from 'frappe-ui'
import { ScrollArea as FrappeScrollArea } from 'frappe-ui'
import {
  List,
  ListCell,
  ListHeader,
  ListRow,
  ListRows,
} from 'frappe-ui/list'
import ListPaginator from '@/shared/components/ListPaginator.vue'
import ReportColumnHeader from './ReportColumnHeader.vue'
import ReportOverflowText from './ReportOverflowText.vue'
import { ReportColumnWidths } from '../reportColumns'
import type {
  ReportCell,
  ReportColumn,
  ReportRow,
} from '../reportTypes'

const props = withDefaults(
  defineProps<{
    reportKey: string
    columns: ReportColumn[]
    rows: ReportRow[]
    loading?: boolean
    emptyText: string
    usePagination?: boolean
    entryCount?: number
  }>(),
  { loading: false, usePagination: false, entryCount: 0 },
)

const emit = defineEmits<{
  select: [row: ReportRow]
  open: [row: ReportRow]
}>()

const columnWidths = new ReportColumnWidths(props.reportKey)
const columnHeaders = ref<Record<string, any>>({})
const listEl = ref<any>(null)
const collapsed = ref(new Set<string>())
const page = ref(1)
const perPage = ref(50)

const visibleRows = computed(() => {
  const out: ReportRow[] = []
  let hiddenLevel: number | null = null
  for (const row of props.rows) {
    if (hiddenLevel !== null && (row.level ?? 0) > hiddenLevel) continue
    hiddenLevel = null
    out.push(row)
    if (row.isGroup && collapsed.value.has(row.id)) {
      hiddenLevel = row.level ?? 0
    }
  }
  return out
})

const entryRowIndexes = computed(() =>
  visibleRows.value.flatMap((row, index) =>
    row.isEmpty || row.isSummary ? [] : [index],
  ),
)

function getPageRow(entry: number) {
  if (!entry) return 0
  return entryRowIndexes.value[entry] ?? visibleRows.value.length
}

const dataSlice = computed(() => {
  if (!props.usePagination) return visibleRows.value
  if (!entryRowIndexes.value.length) return visibleRows.value
  const start = getPageRow((page.value - 1) * perPage.value)
  const end = getPageRow(page.value * perPage.value)
  return visibleRows.value.slice(start, end)
})

const listColumns = computed(() =>
  props.columns.map((column) => `${columnWidths.get(column)}px`),
)

watch(
  () => props.rows,
  () => {
    page.value = 1
  },
)
watch(
  () => props.reportKey,
  () => {
    page.value = 1
    collapsed.value = new Set()
  },
)

function onPerPage(count: number) {
  perPage.value = count
  page.value = 1
}

function alignmentClass(column: ReportColumn) {
  if (column.align === 'right' || column.type === 'currency' || column.type === 'number' || column.type === 'int') {
    return 'justify-end text-end'
  }
  if (column.align === 'center') return 'justify-center text-center'
  return 'justify-start text-start'
}

function cellClass(cell: ReportCell, row: ReportRow) {
  const classes: string[] = []
  const column = props.columns[row.cells.indexOf(cell)]
  if (cell.align === 'right' || (cell.align == null && column && (column.type === 'currency' || column.type === 'number' || column.type === 'int'))) {
    classes.push('justify-end text-end')
  } else if (cell.align === 'center') {
    classes.push('justify-center text-center')
  } else {
    classes.push('justify-start text-start')
  }
  if (cell.color === 'red') classes.push('text-ink-red-5')
  else if (cell.color === 'green') classes.push('text-ink-green-5')
  else if (!cell.value || cell.rawValue === 0 || cell.rawValue === '0') classes.push('text-ink-gray-5')
  else classes.push(row.isGroup ? 'text-ink-gray-7' : 'text-ink-gray-8')
  if (cell.bold) classes.push('text-base-bold')
  else if (row.isGroup) classes.push('text-sm-semibold')
  if (cell.italic) classes.push('italic')
  return classes
}

function rowClass(row: ReportRow) {
  if (row.isEmpty) return 'pointer-events-none'
  if (row.isGroup) return 'cursor-pointer'
  if (row.transactionId) return 'cursor-pointer hover:bg-surface-gray-2'
  if (!row.isSummary) return 'cursor-pointer hover:bg-surface-gray-2'
  return ''
}

function indentStyle(cell: ReportCell) {
  return cell.indent ? { paddingInlineStart: `${cell.indent * 2}rem` } : undefined
}

function rowClick(row: ReportRow) {
  if (row.isEmpty) return undefined
  if (row.isGroup) {
    return () => toggleGroup(row)
  }
  if (row.transactionId) {
    return () => emit('open', row)
  }
  return () => emit('select', row)
}

function toggleGroup(row: ReportRow) {
  const next = new Set(collapsed.value)
  if (next.has(row.id)) next.delete(row.id)
  else next.add(row.id)
  collapsed.value = next
}

function fitColumn(column: ReportColumn, index: number) {
  const header = columnHeaders.value[column.key]?.$el as HTMLElement | undefined
  const body = listEl.value?.$el as HTMLElement | undefined
  if (!header || !body) return
  columnWidths.fit(column, index, props.rows, header, body)
}
</script>
