<script setup lang="ts">
import { ListHeader } from 'frappe-ui/list'
</script>

<template>
  <ListHeader
    class="sticky top-0 z-10 bg-surface-base [&_[data-slot=list-header-cell]]:text-sm-medium"
  >
    <slot />
  </ListHeader>
</template>
