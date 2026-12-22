<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { ErrorMessage, Spinner } from 'frappe-ui'

const { t } = useI18n()

withDefaults(
  defineProps<{
    loading?: boolean
    error?: string | null
    empty?: boolean
    icon?: string
    emptyMessage?: string
    emptyDescription?: string
  }>(),
  {
    loading: false,
    error: null,
    empty: false,
    icon: 'lucide-inbox',
  },
)
</script>

<template>
  <div v-if="loading" class="flex justify-center py-10">
    <Spinner />
  </div>

  <ErrorMessage v-else-if="error" :message="error" />

  <div
    v-else-if="empty"
    class="flex flex-col items-center justify-center gap-3 px-8 py-10 text-center"
  >
    <div class="rounded-full bg-surface-gray-2 p-3 text-ink-gray-5">
      <span :class="[icon, 'size-6']" aria-hidden="true" />
    </div>
    <p class="text-base text-ink-gray-7">
      {{ emptyMessage ?? t('shared.noResults') }}
    </p>
    <p v-if="emptyDescription" class="text-sm text-ink-gray-5">
      {{ emptyDescription }}
    </p>
    <slot name="action" />
  </div>

  <slot v-else />
</template>
