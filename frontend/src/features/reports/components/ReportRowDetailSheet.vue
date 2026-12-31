<template>
  <BottomSheet v-model:open="open" :title="title">
    <div class="px-4 pb-[max(env(safe-area-inset-bottom),1rem)]">
      <dl>
        <div
          v-for="detail in details"
          :key="detail.key"
          class="flex min-h-11 items-center justify-between gap-4 border-b border-outline-gray-1 py-2 text-md"
        >
          <dt class="shrink-0 text-ink-gray-5">{{ detail.label }}</dt>
          <dd
            class="min-w-0 text-end tabular-nums text-ink-gray-8 [overflow-wrap:anywhere]"
            :class="{ 'text-md-semibold': detail.emphasis }"
          >
            {{ detail.value }}
          </dd>
        </div>
      </dl>
      <Button
        v-if="row?.transactionId"
        class="mt-4 w-full"
        size="md"
        :label="t('reports.openTransaction')"
        @click="openTransaction"
      />
    </div>
  </BottomSheet>
</template>

<script setup lang="ts">
import { BottomSheet, Button } from 'frappe-ui'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { ReportColumn, ReportRow } from '../reportTypes'

const props = defineProps<{
  title: string
  columns: ReportColumn[]
  row: ReportRow | null
}>()
const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ 'open-transaction': [transactionId: string] }>()
const { t } = useI18n()

const details = computed(() => {
  if (!props.row) return []
  return props.columns.flatMap((column, index) => {
    if (column.label === '#') return []
    const value = props.row?.cells[index]?.value ?? ''
    return {
      key: column.key,
      label: column.label,
      value: value || '—',
      emphasis: Boolean(props.row?.cells[index]?.bold),
    }
  })
})

function openTransaction() {
  if (!props.row?.transactionId) return
  open.value = false
  emit('open-transaction', props.row.transactionId)
}
</script>
