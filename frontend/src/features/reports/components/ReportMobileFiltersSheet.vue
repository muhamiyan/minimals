<template>
  <BottomSheet v-model:open="open" :title="t('reports.filters')">
    <div class="flex flex-col gap-4 px-4 pb-[max(env(safe-area-inset-bottom),1rem)]">
      <template v-for="field in fields" :key="field.key">
        <DateRangePicker
          v-if="field.type === 'dateRange'"
          :model-value="rangeValue(field.fromKey, field.toKey)"
          :placeholder="field.label"
          size="md"
          variant="outline"
          dual-pane
          :format="datePickerFormat"
          :required="field.required"
          @update:model-value="(range: [string, string] | []) => setRange(field.fromKey, field.toKey, range)"
        >
          <template #prefix>
            <span
              class="lucide-calendar-range size-4 text-ink-gray-5"
              aria-hidden="true"
            />
          </template>
        </DateRangePicker>
        <Select size="md"
          v-else-if="field.type === 'select'"
          :model-value="draft[field.key] ?? ''"
          :label="field.label"
          :placeholder="field.placeholder"
          :options="selectOptions(field)"
          @update:model-value="(value: any) => setValue(field.key, value ?? '')"
        />
        <DatePicker
          v-else-if="field.type === 'date'"
          :model-value="draft[field.key] ?? ''"
          :label="field.label"
          size="md"
          variant="outline"
          :format="datePickerFormat"
          :required="field.required"
          @update:model-value="(value: any) => setValue(field.key, value ?? '')"
        />
        <FormControl size="md"
          v-else-if="field.type === 'int'"
          :model-value="draft[field.key] ?? ''"
          type="number"
          :label="field.label"
          :min="field.min"
          @update:model-value="(value: any) => setValue(field.key, value)"
        />
        <TabButtons
          v-else-if="field.type === 'tabs'"
          :model-value="draft[field.key] ?? ''"
          :options="field.options"
          :aria-label="field.label"
          fluid
          @update:model-value="(value) => setValue(field.key, value)"
        />
        <Checkbox size="md"
          v-else-if="field.type === 'checkbox'"
          :model-value="Boolean(draft[field.key])"
          :label="field.label"
          @update:model-value="(value: any) => setValue(field.key, Boolean(value))"
        />
      </template>

      <footer
        class="sticky bottom-0 -mx-4 flex gap-2 border-t border-outline-gray-1 bg-surface-base px-4 pt-3"
      >
        <Button class="flex-1" size="md" :label="t('reports.clear')" @click="clear" />
        <Button
          class="flex-1"
          size="md"
          variant="solid"
          :label="t('reports.apply')"
          @click="apply"
        />
      </footer>
    </div>
  </BottomSheet>
</template>

<script setup lang="ts">
import {
  BottomSheet,
  Button,
  Checkbox,
  DatePicker,
  DateRangePicker,
  FormControl,
  Select,
  TabButtons,
} from 'frappe-ui'
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { datePickerFormat } from '@/shared/format'
import type { ReportFilterField } from '../reportTypes'

const props = defineProps<{
  fields: ReportFilterField[]
  filters: Record<string, any>
  defaults: Record<string, any>
}>()
const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ apply: [filters: Record<string, any>] }>()
const { t } = useI18n()

const draft = ref<Record<string, any>>({})

watch(open, (isOpen) => {
  if (isOpen) draft.value = { ...props.filters }
})

function rangeValue(fromKey: string, toKey: string): [string, string] | [] {
  const from = draft.value[fromKey]
  const to = draft.value[toKey]
  return from && to ? [String(from), String(to)] : []
}

function setRange(fromKey: string, toKey: string, range: [string, string] | []) {
  draft.value = {
    ...draft.value,
    [fromKey]: range?.[0] ?? '',
    [toKey]: range?.[1] ?? '',
  }
}

function setValue(key: string, value: any) {
  draft.value = { ...draft.value, [key]: value }
}

function selectOptions(field: Extract<ReportFilterField, { type: 'select' }>) {
  return [
    ...(field.allowAll !== false ? [{ label: t('reports.all'), value: '' }] : []),
    ...field.options,
  ]
}

function clear() {
  draft.value = { ...props.defaults }
}

function apply() {
  emit('apply', { ...draft.value })
  open.value = false
}
</script>
