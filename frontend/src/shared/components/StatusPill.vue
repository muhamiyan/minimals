<script setup lang="ts">
import { computed } from 'vue'
import { Badge } from 'frappe-ui'

const props = defineProps<{
  status: string
  /** Explicit tone; wins over the theme map. */
  theme?: string
  themes?: Record<string, string>
}>()

const DEFAULT_THEMES: Record<string, string> = {
  active: 'green',
  success: 'green',
  paid: 'green',
  submitted: 'green',
  enabled: 'green',
  inactive: 'gray',
  draft: 'gray',
  closed: 'gray',
  disabled: 'gray',
  pending: 'amber',
  unpaid: 'amber',
  warning: 'amber',
  saved: 'blue',
  info: 'blue',
  error: 'red',
  failed: 'red',
  cancelled: 'red',
  canceled: 'red',
}

const tone = computed(
  () =>
    props.theme ??
    (props.themes ?? DEFAULT_THEMES)[props.status.toLowerCase()] ??
    'gray',
)
</script>

<template>
  <Badge :label="status" :theme="tone as never" variant="subtle" />
</template>
