<template>
  <div>
    <List
      class="list-row-px-4"
      :columns="['minmax(0,1fr)', 'auto']"
    >
      <template v-for="section in sections" :key="section.key">
        <ListGroup v-if="section.date" :label="section.date" sticky>
          <ListRow
            v-for="entry in section.rows"
            :key="entry.row.id"
            class="min-h-17 py-2"
            @click="emit('select', entry.row)"
          >
            <ListCell>
              <div class="min-w-0">
                <div class="truncate text-lg text-ink-gray-8">
                  {{ entry.title }}
                </div>
                <div
                  v-if="entry.meta"
                  class="mt-0.5 truncate text-md text-ink-gray-5"
                >
                  {{ entry.meta }}
                </div>
              </div>
            </ListCell>
            <ListCell class="justify-end">
              <div class="whitespace-nowrap text-end tabular-nums">
                <div class="text-lg-medium text-ink-gray-8">
                  <span dir="ltr">{{ entry.amount }}</span>
                </div>
                <div class="mt-0.5 text-md text-ink-gray-5">
                  {{ t('reports.balance') }}
                  <span dir="ltr">{{ entry.balance }}</span>
                </div>
              </div>
            </ListCell>
          </ListRow>
        </ListGroup>
        <ListRow
          v-else
          :value="section.row!.id"
          class="min-h-13 bg-surface-gray-1 text-lg-semibold text-ink-gray-8"
          @click="onSummaryClick(section.row!)"
        >
          <ListCell>
            <span class="truncate">{{ summaryTitle(section.row!) }}</span>
          </ListCell>
          <ListCell class="justify-end tabular-nums">
            <span dir="ltr">{{ summaryBalance(section.row!) }}</span>
          </ListCell>
        </ListRow>
      </template>
    </List>

    <div v-if="hasMore" class="flex justify-center px-4 pt-4">
      <Button
        size="md"
        :label="t('reports.loadMore')"
        @click="limit += pageSize"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { Button } from 'frappe-ui'
import {
  List,
  ListCell,
  ListGroup,
  ListRow,
} from 'frappe-ui/list'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import type {
  ReportColumn,
  ReportPhoneEntriesLayout,
  ReportRow,
} from '../reportTypes'

const props = defineProps<{
  columns: ReportColumn[]
  rows: ReportRow[]
  layout: ReportPhoneEntriesLayout
}>()
const emit = defineEmits<{ select: [row: ReportRow] }>()
const { t } = useI18n()

const pageSize = 50
const limit = ref(pageSize)
const indexes = computed(() =>
  Object.fromEntries(props.columns.map((column, index) => [column.key, index])),
)

watch(
  () => props.rows,
  () => {
    limit.value = pageSize
  },
)

function cell(row: ReportRow, key: string) {
  const index = indexes.value[key]
  return index === undefined ? undefined : row.cells[index]
}

function text(row: ReportRow, key: string) {
  return cell(row, key)?.value ?? ''
}

function entryRows() {
  return props.rows.filter((row) => !row.isEmpty && !row.isSummary)
}

const sections = computed(() => {
  const out: {
    key: string
    date?: string
    row?: ReportRow
    rows: { row: ReportRow; title: string; meta: string; amount: string; balance: string }[]
  }[] = []
  let entriesSeen = 0
  for (const row of props.rows) {
    if (row.isEmpty) continue
    if (row.isSummary) {
      out.push({ key: row.id, row, rows: [] })
      continue
    }
    if (entriesSeen >= limit.value) continue
    entriesSeen += 1
    const date = text(row, props.layout.dateKey)
    const entry = {
      row,
      title: text(row, props.layout.titleKey),
      meta: props.layout.metaKeys
        .map((key) => text(row, key))
        .filter(Boolean)
        .join(' · '),
      amount: entryAmount(row),
      balance: text(row, props.layout.balanceKey),
    }
    const last = out[out.length - 1]
    if (last?.date && last.date === date) {
      last.rows.push(entry)
    } else {
      out.push({ key: row.id, date, rows: [entry] })
    }
  }
  return out
})

function entryAmount(row: ReportRow) {
  const debit = cell(row, props.layout.debitKey)?.value ?? ''
  const credit = cell(row, props.layout.creditKey)?.value ?? ''
  const debitRaw = Number(cell(row, props.layout.debitKey)?.rawValue ?? 0)
  const creditRaw = Number(cell(row, props.layout.creditKey)?.rawValue ?? 0)
  if (debitRaw) return `${debit} Dr`
  if (creditRaw) return `${credit} Cr`
  return ''
}

function summaryTitle(row: ReportRow) {
  return text(row, props.layout.titleKey) || t('reports.total')
}

function summaryBalance(row: ReportRow) {
  return text(row, props.layout.balanceKey)
}

function onSummaryClick(row: ReportRow) {
  emit('select', row)
}

const hasMore = computed(() => entryRows().length > limit.value)
</script>
