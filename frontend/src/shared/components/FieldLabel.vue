<script setup lang="ts">
import { useI18n } from 'vue-i18n'

withDefaults(
  defineProps<{
    label: string
    required?: boolean
  }>(),
  { required: false },
)

const { t } = useI18n()
</script>

<template>
  <span class="flex min-w-0 items-center gap-1.5">
    <span class="min-w-0 truncate">{{ label }}</span>
    <template v-if="required">
      <span class="select-none text-ink-red-5" aria-hidden="true">*</span>
      <span class="sr-only">{{ t('shared.requiredAria') }}</span>
    </template>
  </span>
</template>
