<template>
  <Select size="md"
    :model-value="modelValue ?? ''"
    :options="normalizedOptions"
    class="!h-auto !border-0 !bg-transparent !p-0 !shadow-none"
    @update:model-value="onChange"
  >
    <template #trigger>
      <span
        class="inline-flex h-7 max-w-72 items-center gap-2 rounded-4 border border-outline-gray-2 bg-surface-base px-2 text-base text-ink-gray-8 transition-colors hover:border-outline-gray-3"
      >
        <span class="shrink-0 text-ink-gray-5">{{ label }}</span>
        <span class="min-w-0 truncate">{{ selectedLabel }}</span>
        <span
          class="lucide-chevron-down size-4 shrink-0 text-ink-gray-4"
          aria-hidden="true"
        />
      </span>
    </template>
  </Select>
</template>

<script setup lang="ts">
import { Select } from 'frappe-ui'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { ReportFilterOption } from '../reportTypes'

const props = withDefaults(
  defineProps<{
    label: string
    modelValue?: string | null
    options: ReportFilterOption[]
    allowAll?: boolean
  }>(),
  { allowAll: true },
)
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()
const { t } = useI18n()

const normalizedOptions = computed(() => [
  ...(props.allowAll ? [{ label: t('reports.all'), value: '' }] : []),
  ...props.options,
])

const selectedLabel = computed(() => {
  const value = props.modelValue ?? ''
  const match = normalizedOptions.value.find(
    (option) => option.value === value,
  )
  return match?.label ?? t('reports.all')
})

function onChange(value: unknown) {
  emit('update:modelValue', value == null ? '' : String(value))
}
</script>
