<script setup lang="ts">
import { computed } from 'vue'
import { Checkbox, Select, TextInput, type SelectOptionValue } from 'frappe-ui'

import type { FilterField, FilterRow } from './filter-types'

const props = defineProps<{
  field?: FilterField
  modelValue: FilterRow['value']
}>()

const emit = defineEmits<{
  'update:modelValue': [value: FilterRow['value']]
}>()

const isChoice = computed(
  () => props.field?.fieldtype === 'Select' || props.field?.fieldtype === 'Link',
)

const textValue = computed(() => (props.modelValue == null ? '' : String(props.modelValue)))

const choiceValue = computed<SelectOptionValue | null>(() => {
  const value = props.modelValue
  if (typeof value === 'boolean') return String(value)
  return value
})

const inputType = computed(() => (props.field?.fieldtype === 'Date' ? 'date' : 'text'))
</script>

<template>
  <Select size="md"
    v-if="isChoice"
    :model-value="choiceValue"
    :options="field?.options ?? []"
    :aria-label="field?.label"
    @update:model-value="(value) => emit('update:modelValue', value as FilterRow['value'])"
  />
  <Checkbox size="md"
    v-else-if="field?.fieldtype === 'Check'"
    :model-value="Boolean(modelValue)"
    :label="field?.label"
    @update:model-value="(value) => emit('update:modelValue', Boolean(value))"
  />
  <TextInput size="md"
    v-else
    :model-value="textValue"
    :type="inputType"
    :aria-label="field?.label"
    @update:model-value="(value) => emit('update:modelValue', value)"
  />
</template>
