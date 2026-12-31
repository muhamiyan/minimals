<script setup lang="ts">
import { Tooltip } from 'frappe-ui'

withDefaults(
  defineProps<{
    text?: string
    wrapperClass?: string
  }>(),
  { wrapperClass: 'w-full min-w-0' },
)
</script>

<template>
  <Tooltip :text="text ?? ''" :disabled="!text">
    <div :class="wrapperClass">
      <slot />
    </div>
  </Tooltip>
</template>
