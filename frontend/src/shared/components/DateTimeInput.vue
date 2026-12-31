<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { DateTimePicker } from 'frappe-ui'

import { timeFormat } from '@/app/i18n'
import { datePickerFormat } from '@/shared/format'

const props = defineProps<{
  modelValue?: string
  label?: string
  required?: boolean
  disabled?: boolean
  placeholder?: string
  size?: 'xs' | 'sm' | 'md' | 'lg'
}>()

const emit = defineEmits<{ 'update:modelValue': [value: string] }>()

const { locale, t } = useI18n()

const displayFormat = computed(() => {
  const time =
    timeFormat.value === '12h' ||
    (timeFormat.value === 'auto' && locale.value === 'en')
      ? 'hh:mm A'
      : 'HH:mm'
  return `${datePickerFormat.value} ${time}`
})

function normalize(value: string): string {
  if (!value) return ''
  const spaced = value.replace('T', ' ')
  return /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/.test(spaced) ? `${spaced}:00` : spaced
}

const inner = computed({
  get: () => normalize(props.modelValue ?? ''),
  set: (value: string) =>
    emit('update:modelValue', value ? value.replace(' ', 'T').slice(0, 16) : ''),
})
</script>

<template>
  <DateTimePicker
    v-model="inner"
    :label="label"
    :required="required"
    :disabled="disabled"
    :placeholder="placeholder ?? t('shared.selectDateTime')"
    :format="displayFormat"
    :size="size ?? 'md'"
  />
</template>
