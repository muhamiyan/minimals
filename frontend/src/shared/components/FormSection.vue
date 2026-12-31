<script setup lang="ts">
import { computed, ref, useSlots } from 'vue'
import { Tooltip } from 'frappe-ui'
import { Accordion } from 'frappe-ui/experimental'

const props = withDefaults(
  defineProps<{
    title?: string
    titleTooltip?: string
    description?: string
    columns?: 1 | 2 | 3
    gridClass?: string
    collapsible?: boolean
  }>(),
  { columns: 2, collapsible: true },
)

const slots = useSlots()
const open = ref<string | undefined>('section')

const gridClasses = computed(() => {
  if (props.gridClass) return props.gridClass
  return [
    'grid grid-cols-1 items-start gap-4 gap-x-8 [&>*]:min-w-0',
    props.columns >= 2 ? 'md:grid-cols-2' : '',
    props.columns >= 3 ? 'lg:grid-cols-3' : '',
  ]
})

const canCollapse = computed(
  () => Boolean(props.title && props.collapsible && !slots.actions),
)
</script>

<template>
  <section v-if="canCollapse" class="min-w-0 py-5">
    <div class="-mx-2">
      <Accordion
        v-model="open"
        :items="[{ value: 'section', title: title ?? '' }]"
        heading-tag="h2"
      >
        <template #item-label>
          <Tooltip v-if="titleTooltip" :text="titleTooltip">
            <span class="cursor-help">{{ title }}</span>
          </Tooltip>
          <template v-else>{{ title }}</template>
        </template>
        <template #item-content>
          <p v-if="description" class="mb-4 text-p-sm text-ink-gray-5">
            {{ description }}
          </p>
          <div :class="gridClasses">
            <slot />
          </div>
        </template>
      </Accordion>
    </div>
  </section>

  <section v-else class="min-w-0 py-5">
    <header
      v-if="title || description || $slots.actions"
      class="mb-4 flex items-start justify-between gap-3"
    >
      <div class="min-w-0">
        <h2 v-if="title" class="text-base-medium text-ink-gray-8">
          <Tooltip v-if="titleTooltip" :text="titleTooltip">
            <span class="cursor-help">{{ title }}</span>
          </Tooltip>
          <template v-else>{{ title }}</template>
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
