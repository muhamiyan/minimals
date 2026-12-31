<template>
  <ListHeaderCell class="group relative">
    <ReportOverflowText :value="label" />
    <template #suffix>
      <ColumnResizeHandle
        :label="label"
        :width="width"
        @resize="$emit('resize', $event)"
        @commit="$emit('commit', $event)"
        @fit="$emit('fit')"
      />
    </template>
  </ListHeaderCell>
</template>

<script setup lang="ts">
import { ListHeaderCell } from 'frappe-ui/list'
import ColumnResizeHandle from '@/shared/components/ColumnResizeHandle.vue'
import ReportOverflowText from './ReportOverflowText.vue'

defineProps<{
  label: string
  width?: number
}>()
defineEmits<{
  resize: [width: number | undefined]
  commit: [width: number]
  fit: []
}>()
</script>
