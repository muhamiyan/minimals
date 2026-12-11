<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { Select, type SelectOptionValue } from 'frappe-ui'

const { t } = useI18n()

const model = defineModel<number>({ default: 20 })

const props = withDefaults(
  defineProps<{
    options?: { label: string; value: number }[]
  }>(),
  {},
)

const defaultOptions = computed(() =>
  [10, 20, 50, 100, 200].map((n) => ({
    label: t('shared.perPage', { n }),
    value: n,
  })),
)

function onUpdate(value: SelectOptionValue | null | undefined) {
  if (typeof value === 'number') model.value = value
}
</script>

<template>
  <Select
    :model-value="model"
    :options="props.options ?? defaultOptions"
    :aria-label="t('shared.perPageLabel')"
    class="w-full"
    @update:model-value="onUpdate"
  />
</template>
