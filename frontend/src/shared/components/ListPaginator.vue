<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button, TabButtons, TextInput, Tooltip } from 'frappe-ui'

const props = withDefaults(
  defineProps<{
    total: number
    page: number
    perPage: number
    allowedCounts?: number[]
  }>(),
  { allowedCounts: () => [20, 50, 100, 200] },
)

const emit = defineEmits<{
  'update:page': [page: number]
  'update:perPage': [perPage: number]
}>()

const { t } = useI18n()

const maxPages = computed(() =>
  Math.max(1, Math.ceil(props.total / Math.max(1, props.perPage))),
)

const rangeLabel = computed(() => {
  const end = Math.min(props.page * props.perPage, props.total)
  const start = Math.min((props.page - 1) * props.perPage + 1, end)
  return `${start} - ${end}`
})

const countOptions = computed(() =>
  props.allowedCounts
    .filter((count) => props.total >= count)
    .map((value) => ({ label: String(value), value })),
)

function goTo(page: number): void {
  const next = Math.min(Math.max(1, page), maxPages.value)
  if (next !== props.page) emit('update:page', next)
}

function commitPage(event: Event): void {
  const input = event.target as HTMLInputElement
  const parsed = Number.parseInt(input.value, 10)
  if (Number.isNaN(parsed)) {
    input.value = String(props.page)
    return
  }
  goTo(parsed)
  input.value = String(Math.min(Math.max(1, parsed), maxPages.value))
}

function setCount(value: string | number): void {
  const count = Number(value)
  if (!Number.isFinite(count) || count === props.perPage) return
  emit('update:perPage', count)
}
</script>

<template>
  <div
    class="grid h-12 grid-cols-3 items-center px-3 text-sm text-ink-gray-8 select-none sm:px-5"
  >
    <div class="justify-self-start text-ink-gray-5 tabular-nums">
      {{ rangeLabel }}
    </div>

    <div class="flex items-center justify-self-center gap-1">
      <Button
        variant="ghost"
        size="xs"
        icon="lucide-chevron-left"
        class="rtl-rotate-180"
        :disabled="page <= 1"
        :label="t('shared.prevPage')"
        :tooltip="t('shared.prevPage')"
        @click="goTo(page - 1)"
      />
      <div
        class="grid items-center gap-1 rounded-4 bg-surface-gray-2 px-1 text-base tabular-nums"
        :style="{
          gridTemplateColumns: `calc(${String(maxPages).length}ch + 1rem) auto calc(${String(maxPages).length}ch + 1rem)`,
        }"
      >
        <Tooltip :text="t('tooltip.pageNumber')">
          <TextInput
            type="number"
            :aria-label="t('shared.pageNumber')"
            class="min-w-0"
            variant="ghost"
            size="md"
            :model-value="page"
            min="1"
            :max="maxPages"
            @change="commitPage"
          />
        </Tooltip>
        <span class="text-ink-gray-5">/</span>
        <span class="text-center">{{ maxPages }}</span>
      </div>
      <Button
        variant="ghost"
        size="xs"
        icon="lucide-chevron-right"
        class="rtl-rotate-180"
        :disabled="page >= maxPages"
        :label="t('shared.nextPage')"
        :tooltip="t('shared.nextPage')"
        @click="goTo(page + 1)"
      />
    </div>

    <Tooltip v-if="countOptions.length" :text="t('tooltip.perPage')">
      <TabButtons
        class="justify-self-end"
        :options="countOptions"
        :model-value="perPage"
        :aria-label="t('shared.perPageLabel')"
        @update:model-value="setCount"
      />
    </Tooltip>
  </div>
</template>
