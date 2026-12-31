<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button, Popover, Select } from 'frappe-ui'

import FilterValueInput from './FilterValueInput.vue'
import {
  conditionsFor,
  isValuelessCondition,
  newFilterRow,
  normalizeFilterRows,
  type FilterField,
  type FilterRow,
} from './filter-types'

const props = withDefaults(
  defineProps<{
    fields: FilterField[]
    modelValue?: FilterRow[]
    /** Icon-only trigger for compact surfaces such as a mobile header. */
    iconOnly?: boolean
    triggerVariant?: 'outline' | 'ghost' | 'subtle'
  }>(),
  { iconOnly: false, triggerVariant: 'subtle' },
)

const emit = defineEmits<{
  'update:modelValue': [rows: FilterRow[]]
  change: [rows: FilterRow[]]
}>()

const { t } = useI18n()
const open = ref(false)
const draft = ref<FilterRow[]>([])

const applied = computed(() => props.modelValue ?? [])

watch(open, (isOpen) => {
  if (isOpen) draft.value = applied.value.map((row) => ({ ...row }))
})

const triggerLabel = computed(() =>
  applied.value.length
    ? t('shared.filtersApplied', applied.value.length)
    : t('shared.filter'),
)

const fieldOptions = computed(() =>
  props.fields.map((field) => ({ label: field.label, value: field.fieldname })),
)

function fieldFor(row: FilterRow): FilterField | undefined {
  return props.fields.find((field) => field.fieldname === row.fieldname)
}

const CONDITION_LABEL_KEYS: Partial<Record<FilterRow['condition'], string>> =
  {
    like: 'shared.conditions.like',
    'not like': 'shared.conditions.notLike',
    'is set': 'shared.conditions.isSet',
    'is not set': 'shared.conditions.isNotSet',
  }

function conditionLabel(condition: FilterRow['condition']): string {
  const key = CONDITION_LABEL_KEYS[condition]
  return key ? t(key) : condition
}

function conditionOptions(row: FilterRow) {
  return conditionsFor(fieldFor(row)).map((condition) => ({
    label: conditionLabel(condition),
    value: condition,
  }))
}

function update(
  row: FilterRow,
  key: 'fieldname' | 'condition' | 'value',
  value: unknown,
): void {
  if (key === 'fieldname') {
    row.fieldname = String(value)
    row.condition = conditionsFor(fieldFor(row))[0] ?? '='
    row.value = null
    return
  }
  if (key === 'condition') {
    row.condition = value as FilterRow['condition']
    return
  }
  row.value = value as FilterRow['value']
}

function add(): void {
  draft.value.push(newFilterRow(props.fields))
}

function remove(id: string): void {
  draft.value = draft.value.filter((row) => row.id !== id)
}

function apply(): void {
  const rows = normalizeFilterRows(draft.value)
  emit('update:modelValue', rows)
  emit('change', rows)
  open.value = false
}

function clear(): void {
  draft.value = []
  emit('update:modelValue', [])
  emit('change', [])
  open.value = false
}
</script>

<template>
  <Popover
    v-if="fields.length"
    v-model:open="open"
    side="bottom"
    align="end"
    :offset="8"
    :dismissible="false"
  >
    <template #trigger>
      <Button
        :icon="iconOnly ? 'lucide-list-filter' : undefined"
        :icon-left="iconOnly ? undefined : 'lucide-list-filter'"
        :variant="iconOnly ? 'ghost' : triggerVariant"
        :label="iconOnly ? triggerLabel : undefined"
        :tooltip="triggerLabel"
      >
        <template v-if="!iconOnly">{{ triggerLabel }}</template>
      </Button>
    </template>

    <section
      :aria-label="t('shared.filters')"
      class="flex max-h-[var(--reka-popover-content-available-height)] w-[40rem] max-w-[calc(100vw-1.5rem)] flex-col"
    >
      <div class="flex items-start justify-between gap-2">
        <h2 class="shrink-0 px-4 pb-3 pt-4 text-base-semibold text-ink-gray-8">
          {{ t('shared.filters') }}
        </h2>
        <Button
          class="me-2 mt-2"
          icon="lucide-x"
          variant="ghost"
          size="sm"
          :label="t('shared.close')"
          :tooltip="t('shared.close')"
          @click="open = false"
        />
      </div>

      <!-- Not ScrollArea: its focusable viewport would take the popover's first focus from the Field. -->
      <div class="min-h-0 overflow-y-auto px-4 pb-4">
        <div v-if="draft.length" class="flex flex-col gap-4">
          <div
            v-for="(row, index) in draft"
            :key="row.id"
            role="group"
            :aria-label="t('shared.filterN', { n: index + 1 })"
            class="grid grid-cols-[minmax(0,1fr)_minmax(0,1fr)_2rem] items-end gap-2 sm:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_minmax(0,1.25fr)_2rem]"
          >
            <Select size="md"
              :label="t('shared.filterField')"
              :model-value="row.fieldname"
              :options="fieldOptions"
              class="min-w-0"
              @update:model-value="(value) => update(row, 'fieldname', value)"
            />
            <Select size="md"
              :label="t('shared.filterCondition')"
              :model-value="row.condition"
              :options="conditionOptions(row)"
              class="min-w-0"
              @update:model-value="(value) => update(row, 'condition', value)"
            />
            <div
              v-if="isValuelessCondition(row.condition)"
              class="col-span-2 h-8 sm:col-span-1"
            />
            <FilterValueInput
              v-else
              :key="row.fieldname"
              class="col-span-2 min-w-0 sm:col-span-1"
              :field="fieldFor(row)"
              :model-value="row.value"
              @update:model-value="(value) => update(row, 'value', value)"
            />
            <Button
              icon="lucide-x"
              variant="ghost"
              class="col-start-3 row-start-1 mb-1 justify-self-center sm:col-start-4"
              :tooltip="t('shared.removeFilter')"
              :aria-label="t('shared.removeFilterN', { n: index + 1 })"
              @click="remove(row.id)"
            />
          </div>
        </div>
        <p v-else class="px-3 py-10 text-center text-p-sm text-ink-gray-4">
          {{ t('shared.noFilters') }}
        </p>
      </div>

      <footer
        class="flex shrink-0 flex-wrap items-center justify-between gap-2 border-t border-outline-gray-1 p-3"
      >
        <Button icon-left="lucide-plus" variant="ghost" @click="add">
          {{ t('shared.addFilter') }}
        </Button>
        <div v-if="draft.length || applied.length" class="flex items-center gap-2">
          <Button variant="ghost" @click="clear">
            {{ t('shared.clear') }}
          </Button>
          <Button variant="solid" theme="gray" @click="apply">
            {{ t('shared.apply') }}
          </Button>
        </div>
      </footer>
    </section>
  </Popover>
</template>
