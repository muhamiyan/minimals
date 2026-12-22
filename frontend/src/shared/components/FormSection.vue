<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    title?: string
    description?: string
    columns?: 1 | 2 | 3
    gridClass?: string
  }>(),
  { columns: 2 },
)

const gridClasses = computed(() => {
  if (props.gridClass) return props.gridClass
  return [
    'grid grid-cols-1 items-start gap-4 gap-x-8 [&>*]:min-w-0',
    props.columns >= 2 ? 'md:grid-cols-2' : '',
    props.columns >= 3 ? 'lg:grid-cols-3' : '',
  ]
})
</script>

<template>
  <section class="min-w-0 py-5">
    <header
      v-if="title || description || $slots.actions"
      class="mb-4 flex items-start justify-between gap-3"
    >
      <div class="min-w-0">
        <h2 v-if="title" class="text-base-medium text-ink-gray-8">
          {{ title }}
        </h2>
        <p v-if="description" class="mt-1 text-p-sm text-ink-gray-5">
          {{ description }}
        </p>
      </div>
      <div v-if="$slots.actions" class="flex shrink-0 items-center gap-2">
        <slot name="actions" />
      </div>
    </header>

    <div :class="gridClasses">
      <slot />
    </div>
  </section>
</template>
