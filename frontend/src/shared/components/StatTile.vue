<script setup lang="ts">
/**
 * Metric tile: label + prominent value. Nullish values render as a dash;
 * the default slot overrides the value row entirely.
 */
defineProps<{
  label: string
  value?: string | number | null
}>()
</script>

<template>
  <div class="rounded-6 border border-outline-gray-1 bg-surface-elevation-2 p-5">
    <div class="flex min-w-0 items-center justify-between gap-3">
      <div class="min-w-0 truncate text-p-sm text-ink-gray-5">{{ label }}</div>
      <div v-if="$slots.action" class="flex h-0 shrink-0 items-center justify-end">
        <slot name="action" />
      </div>
    </div>
    <div class="mt-2 text-2xl-semibold text-ink-gray-8">
      <slot>{{ value ?? '—' }}</slot>
    </div>
  </div>
</template>
