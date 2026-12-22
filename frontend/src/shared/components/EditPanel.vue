<script setup lang="ts">
import { onMounted, onUnmounted, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { BottomSheet, Button, ScrollArea } from 'frappe-ui'

import { useMediaQuery } from '../composables/useMediaQuery'

defineProps<{
  title: string
  subtitle?: string
  canGoPrevious?: boolean
  canGoNext?: boolean
}>()

const open = defineModel<boolean>('open', { default: false })

const emit = defineEmits<{
  close: []
  previous: []
  next: []
}>()

const { t } = useI18n()
const isDesktop = useMediaQuery('(min-width: 1024px)')

// One close path for every way the panel shuts: the header button, Escape,
// the sheet overlay, or the host clearing `open`.
watch(open, (isOpen, wasOpen) => {
  if (!isOpen && wasOpen) emit('close')
})

function close(): void {
  open.value = false
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape' && open.value) close()
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <BottomSheet v-if="!isDesktop" v-model:open="open" :title="title">
    <div
      class="flex flex-col gap-3 px-4 pb-[max(env(safe-area-inset-bottom),1rem)]"
    >
      <slot />
      <footer
        v-if="$slots.footer"
        class="sticky bottom-0 -mx-4 flex gap-2 bg-surface-base px-4 pb-[max(env(safe-area-inset-bottom),0.5rem)] pt-2"
      >
        <slot name="footer" />
      </footer>
    </div>
  </BottomSheet>

  <aside
    v-else-if="open"
    role="complementary"
    :aria-label="title"
    class="sticky top-0 flex max-h-[calc(100dvh-7rem)] w-[28rem] shrink-0 self-start flex-col border-s border-outline-gray-1 bg-surface-base"
  >
    <header
      class="flex h-12 shrink-0 items-center gap-2 border-b border-outline-gray-1 px-3"
    >
      <div class="min-w-0 flex-1">
        <h2 class="truncate text-lg-semibold text-ink-gray-8">{{ title }}</h2>
        <p v-if="subtitle" class="truncate text-sm text-ink-gray-5">
          {{ subtitle }}
        </p>
      </div>
      <slot name="header" />
      <Button
        v-if="canGoPrevious"
        variant="ghost"
        icon="lucide-chevron-left"
        :tooltip="t('shared.previous')"
        :aria-label="t('shared.previous')"
        @click="emit('previous')"
      />
      <Button
        v-if="canGoNext"
        variant="ghost"
        icon="lucide-chevron-right"
        :tooltip="t('shared.next')"
        :aria-label="t('shared.next')"
        @click="emit('next')"
      />
      <Button
        variant="ghost"
        icon="lucide-x"
        :tooltip="t('shared.close')"
        :aria-label="t('shared.close')"
        @click="close"
      />
    </header>

    <ScrollArea class="min-h-0 flex-1" viewport-class="p-4">
      <slot />
    </ScrollArea>

    <footer
      v-if="$slots.footer"
      class="flex shrink-0 gap-2 border-t border-outline-gray-1 p-3"
    >
      <slot name="footer" />
    </footer>
  </aside>
</template>
