<script setup lang="ts">
import Pagination from './Pagination.vue'
import PerPageSelect from './PerPageSelect.vue'

withDefaults(
  defineProps<{
    total: number
    page: number
    always?: boolean
  }>(),
  { always: true },
)

const perPage = defineModel<number>('perPage', { default: 20 })

const emit = defineEmits<{
  'update:page': [page: number]
}>()
</script>

<template>
  <div
    class="mt-1 flex h-8 items-center justify-between rounded-b-6 bg-surface-gray-2 px-3"
  >
    <div class="w-36 shrink-0">
      <PerPageSelect v-model="perPage" />
    </div>
    <Pagination
      :always="always"
      align="end"
      :total="total"
      :page="page"
      :per-page="perPage"
      @update:page="emit('update:page', $event)"
    />
  </div>
</template>
