<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button, Combobox, FormLabel, ScrollArea, Select, TextInput, Tooltip } from 'frappe-ui'
import {
  List,
  ListCell,
  ListHeader,
  ListHeaderCell,
  ListRow,
  ListRows,
} from 'frappe-ui/list'

import ColumnResizeHandle from './ColumnResizeHandle.vue'
import { ColumnWidths } from './columnWidths'
import type { GridColumn } from './editableGrid'

type Row = Record<string, unknown>

const { t } = useI18n()

const props = withDefaults(
  defineProps<{
    columns: GridColumn[]
    rows: object[]
    minRows?: number
    addLabel?: string
    removeLabel?: string
    serialNoLabel?: string
    label?: string
    required?: boolean
    showTotalRow?: boolean
  }>(),
  { minRows: 1, serialNoLabel: '#', showTotalRow: false, required: false },
)

const emit = defineEmits<{
  'add-row': []
  'remove-row': [index: number]
  'cell-commit': [payload: { rowIndex: number; columnId: string }]
}>()

const columnWidths = new ColumnWidths('minimals:editable-grid-columns')
const widths = ref<Record<string, number>>({ ...columnWidths.widths })

function setWidth(key: string, width: number | undefined, persist = false) {
  columnWidths.set(key, width, persist)
  widths.value = { ...columnWidths.widths }
}

const MIN_WIDTH_REM: Record<GridColumn['type'], number> = {
  text: 8,
  number: 6,
  select: 8,
  account: 9,
  action: 2.5,
}

const DEFAULT_TRACKS: Record<GridColumn['type'], string> = {
  text: `minmax(${MIN_WIDTH_REM.text}rem, 1fr)`,
  number: `minmax(${MIN_WIDTH_REM.number}rem, 1fr)`,
  select: `minmax(${MIN_WIDTH_REM.select}rem, 1fr)`,
  account: `minmax(${MIN_WIDTH_REM.account}rem, 1.5fr)`,
  action: `${MIN_WIDTH_REM.action}rem`,
}

const tracks = computed(() => [
  '2rem',
  ...props.columns.map((column) =>
    widths.value[column.id]
      ? `${widths.value[column.id]}px`
      : DEFAULT_TRACKS[column.type],
  ),
])

const minimumWidth = computed(() => {
  let fixed = 0
  let rem = 2
  for (const column of props.columns) {
    const width = widths.value[column.id]
    if (width) fixed += width
    else rem += MIN_WIDTH_REM[column.type]
  }
  const gaps = props.columns.length * 0.5
  return `calc(${rem + gaps}rem + ${fixed}px)`
})

function rowAt(index: number): Row | undefined {
  return props.rows[index] as Row | undefined
}

function cellValue(index: number, columnId: string): unknown {
  return rowAt(index)?.[columnId]
}

function onInput(index: number, columnId: string, value: unknown) {
  const row = rowAt(index)
  if (!row) return
  row[columnId] = value
}

function sanitizeNumeric(raw: string): string {
  let clean = raw.replace(/[^\d.]/g, '')
  const firstDot = clean.indexOf('.')
  if (firstDot !== -1) {
    clean =
      clean.slice(0, firstDot + 1) +
      clean.slice(firstDot + 1).replace(/\./g, '')
  }
  return clean
}

/** Digits and one decimal point only; editing keys still pass. */
function blockNonNumericKey(event: KeyboardEvent) {
  if (event.ctrlKey || event.metaKey || event.altKey) return
  if (event.key.length === 1 && !/[0-9.]/.test(event.key)) {
    event.preventDefault()
  }
}

/**
 * Numeric cells: fix the DOM value when the sanitizer drops characters (pastes
 * included), then commit so the parent can zero the opposite debit/credit.
 */
function onNumericInput(index: number, columnId: string, event: Event) {
  const input = event.target as HTMLInputElement
  const clean = sanitizeNumeric(input.value)
  if (clean !== input.value) input.value = clean
  onInput(index, columnId, clean)
  commit(index, columnId)
}

function commit(index: number, columnId: string) {
  emit('cell-commit', { rowIndex: index, columnId })
}

function removeRow(index: number) {
  if (props.rows.length <= props.minRows) return
  emit('remove-row', index)
}

function addRow() {
  pendingFocus.value = true
  emit('add-row')
}

const wrapper = ref<HTMLDivElement | null>(null)
const pendingFocus = ref(false)

watch(
  () => props.rows.length,
  async () => {
    if (!pendingFocus.value) return
    pendingFocus.value = false
    await nextTick()
    wrapper.value
      ?.querySelector<HTMLElement>(
        `[data-row="${props.rows.length - 1}"] input, [data-row="${props.rows.length - 1}"] button`,
      )
      ?.focus()
  },
)

const totals = computed(() => {
  const result: Record<string, number> = {}
  for (const column of props.columns) {
    if (column.type !== 'number') continue
    result[column.id] = props.rows.reduce((sum, row) => {
      const value = parseFloat(String((row as Row)[column.id] ?? ''))
      return sum + (Number.isNaN(value) ? 0 : value)
    }, 0)
  }
  return result
})

</script>

<template>
  <div class="flex min-w-0 flex-col">
    <FormLabel
      v-if="label"
      class="mb-1"
      :label="label"
      :required="required"
    />
    <div class="max-w-full overflow-hidden rounded-6 border border-outline-gray-1">
      <ScrollArea ref="wrapper" orientation="both" class="w-full" viewport-class="pb-1">
      <div class="min-w-fit">
    <List
      :columns="{ base: tracks }"
      divider="full"
      class="list-gap-2 list-row-px-0 text-base"
      :style="{ minWidth: minimumWidth }"
    >
      <ListHeader class="!h-auto min-h-8 py-1">
        <ListHeaderCell class="justify-center">
          {{ serialNoLabel }}
        </ListHeaderCell>
        <ListHeaderCell
          v-for="column in props.columns"
          :key="column.id"
          class="relative min-w-0 items-center self-stretch px-3 [&>span]:whitespace-normal [&>span]:break-words"
          :class="column.align === 'right' ? 'justify-end text-end' : ''"
        >
          <span
            v-if="column.type === 'action'"
            class="sr-only"
          >{{ column.label }}</span>
          <span v-else class="inline-flex min-w-0 items-center gap-1">
            <Tooltip v-if="column.description" :text="column.description">
              <span class="min-w-0 cursor-help break-words">
                {{ column.label }}
              </span>
            </Tooltip>
            <span v-else class="min-w-0 break-words">
              {{ column.label }}
            </span>
          </span>
          <template v-if="column.type !== 'action'" #suffix>
            <ColumnResizeHandle
              :label="column.label"
              :width="widths[column.id]"
              keep-label
              @resize="(width) => setWidth(column.id, width)"
              @commit="(width) => setWidth(column.id, width, true)"
              @fit="setWidth(column.id, undefined, true)"
            />
          </template>
        </ListHeaderCell>
      </ListHeader>

      <ListRows :items="props.rows" v-slot="{ item, index }">
        <ListRow :data-row="index" class="min-h-12 w-full">
          <ListCell class="justify-center tabular-nums text-ink-gray-4">
            {{ index + 1 }}
          </ListCell>
          <ListCell
            v-for="column in props.columns"
            :key="column.id"
            class="min-w-0 self-center px-1"
            :class="column.align === 'right' ? 'justify-end' : ''"
          >
            <Button
              v-if="column.type === 'action'"
              variant="ghost"
              theme="red"
              icon="lucide-trash-2"
              :label="removeLabel ?? ''"
              :disabled="props.rows.length <= props.minRows"
              @click="removeRow(index)"
            />
            <Select
              v-else-if="column.type === 'select'"
              :model-value="(cellValue(index, column.id) as string) ?? ''"
              :options="column.options ?? []"
              :required="column.required"
              :aria-label="column.label"
              class="w-full min-w-0"
              variant="ghost"
              size="md"
              @update:model-value="
                (value) => {
                  onInput(index, column.id, value)
                  commit(index, column.id)
                }
              "
            />
            <Combobox
              v-else-if="column.type === 'account'"
              :model-value="(cellValue(index, column.id) as string) ?? ''"
              :options="column.options ?? []"
              :required="column.required"
              :aria-label="column.label"
              class="w-full min-w-0"
              variant="ghost"
              size="md"
              @update:model-value="
                (value) => {
                  onInput(index, column.id, value)
                  commit(index, column.id)
                }
              "
            />
            <TextInput
              v-else
              :model-value="String(cellValue(index, column.id) ?? '')"
              :inputmode="column.type === 'number' ? 'decimal' : undefined"
              :required="column.required"
              :aria-label="column.label"
              :placeholder="column.label"
              class="w-full min-w-0"
              :class="column.align === 'right' ? '[&_input]:text-end [&_input]:tabular-nums' : ''"
              variant="ghost"
              size="md"
              @keydown="
                (event: KeyboardEvent) =>
                  column.type === 'number' && blockNonNumericKey(event)
              "
              @input="
                (event: Event) =>
                  column.type === 'number' &&
                  onNumericInput(index, column.id, event)
              "
              @focus="
                (event: FocusEvent) =>
                  column.type === 'number' &&
                  (event.target as HTMLInputElement).select()
              "
              @update:model-value="(value) => onInput(index, column.id, value)"
              @blur="commit(index, column.id)"
            />
          </ListCell>
        </ListRow>
      </ListRows>

      <ListRow
        v-if="addLabel"
        class="min-h-12 border-t border-outline-gray-1 text-ink-gray-5"
        @click="addRow"
      >
        <ListCell class="justify-center">
          <span
            class="lucide-plus size-4 text-ink-gray-5"
            aria-hidden="true"
          />
        </ListCell>
        <ListCell
          class="justify-between px-2"
          style="grid-column: 2 / -1"
        >
          <p>{{ addLabel }}</p>
        </ListCell>
      </ListRow>
    </List>

    <div
      v-if="showTotalRow"
      class="grid items-center border-t border-outline-gray-1 bg-surface-gray-1 px-0 py-1 text-base text-ink-gray-7"
      :style="{ gridTemplateColumns: tracks.join(' '), gap: 'var(--list-gap, 0.5rem)' }"
    >
      <span />
      <span
        v-for="column in props.columns"
        :key="column.id"
        :class="column.align === 'right' ? 'justify-self-end pe-3' : 'ps-3'"
      >
        <div
          v-if="column.type === 'number'"
          class="flex flex-col items-end gap-0.5"
        >
          <span class="text-p-xs text-ink-gray-5">
            {{ t('shared.totalColumn', { column: column.label }) }}
          </span>
          <span class="text-p-sm-medium text-ink-gray-8 tabular-nums">
            {{ totals[column.id] }}
          </span>
        </div>
      </span>
    </div>
    </div>
      </ScrollArea>
    </div>
  </div>
</template>
