<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import { Button, Spinner } from 'frappe-ui'

import PrintSheet from '@/shared/components/PrintSheet.vue'
import { brand } from '@/shared/brand'
import { A4, constructPrintDocument } from '@/shared/print/document'
import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import { useSettingsStore } from '@/features/settings/store'
import {
  useTransactionsStore,
  type TransactionDetail,
} from '@/features/transactions/store'

import { buildTransactionPrintBody } from '../transactionDocument'

const { t } = useI18n()
const route = useRoute()
const settings = useSettingsStore()
const store = useTransactionsStore()

const detail = ref<TransactionDetail | null>(null)
const loading = ref(true)
const preview = ref<HTMLElement | null>(null)
const sheet = ref<InstanceType<typeof PrintSheet> | null>(null)
const scale = ref(1)

const printTitle = computed(
  () => detail.value?.transactionNumber || t('print.title'),
)

const documentHtml = computed(() => {
  if (!detail.value) return ''
  const body = buildTransactionPrintBody(
    detail.value,
    settings.printProfile ?? settings.config,
    brand.logoUrl || undefined,
  )
  return constructPrintDocument(printTitle.value, body, A4)
})

function updateScale() {
  const available = preview.value?.clientWidth ?? 0
  if (available <= 0) return
  const pageWidthPx = A4.width * 37.7952755906
  scale.value = Math.max(Math.min((available - 32) / pageWidthPx, 1), 0.1)
}

function onPrint() {
  sheet.value?.print()
}

onMounted(async () => {
  try {
    const id = String(route.params.id)
    const [transaction] = await Promise.all([
      store.getTransaction(id),
      settings.fetchPrintProfile(),
    ])
    detail.value = transaction
  } finally {
    loading.value = false
  }
  await nextTick()
  updateScale()
  window.addEventListener('resize', updateScale)
})

onUnmounted(() => {
  window.removeEventListener('resize', updateScale)
})
</script>

<template>
  <AppPageHeader
    :title="t('print.title')"
    :mobile-title="detail?.transactionNumber || detail?.description || t('print.title')"
  >
    <template #leading>
      <span class="text-p-sm text-ink-gray-5 max-sm:hidden">
        {{ detail?.description }}
      </span>
    </template>
    <template #actions>
      <Button
        variant="solid"
        theme="gray"
        :label="t('print.print')"
        :disabled="!documentHtml"
        @click="onPrint"
      />
    </template>
    <template #suffix>
      <Button
        variant="ghost"
        theme="gray"
        icon="lucide-printer"
        :label="t('print.print')"
        :tooltip="t('print.print')"
        :disabled="!documentHtml"
        @click="onPrint"
      />
    </template>
  </AppPageHeader>

  <div v-if="loading" class="flex justify-center py-10">
    <Spinner />
  </div>
  <div v-else-if="!detail" class="mx-auto max-w-md px-5 py-16 text-center">
    <span
      class="lucide-printer mx-auto size-8 text-ink-gray-4"
      aria-hidden="true"
    />
    <p class="mt-2 text-p-sm text-ink-gray-5">
      {{ store.error || t('print.notFound') }}
    </p>
  </div>
  <div
    v-else
    ref="preview"
    class="flex flex-1 justify-center overflow-auto bg-surface-gray-1 p-4 pb-10"
  >
    <PrintSheet
      ref="sheet"
      :document="documentHtml"
      :width="A4.width"
      :height="A4.height"
      :scale="scale"
      class="shrink-0 border border-outline-gray-1 shadow-sm"
    />
  </div>
</template>
