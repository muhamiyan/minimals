<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { TextInput } from 'frappe-ui'

const { t } = useI18n()

const search = defineModel<string>('search', { default: '' })

const props = withDefaults(
  defineProps<{
    placeholder?: string
  }>(),
  {},
)
</script>

<template>
  <div class="flex flex-col items-start gap-2">
    <TextInput
      v-model="search"
      type="search"
      :placeholder="props.placeholder ?? t('shared.search')"
      :aria-label="props.placeholder ?? t('shared.search')"
      class="w-full min-w-0 sm:w-56"
    />
    <div
      v-if="$slots.default"
      class="flex w-full min-w-0 flex-wrap items-center gap-2"
    >
      <slot />
    </div>
  </div>
</template>
