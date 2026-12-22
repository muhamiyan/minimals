<script setup lang="ts">
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button } from 'frappe-ui'

import SearchPalette from './search/SearchPalette.vue'

const { t } = useI18n()
const open = ref(false)
</script>

<template>
  <Button
    icon="lucide-search"
    variant="ghost"
    :label="t('menu.search')"
    :tooltip="t('menu.search')"
    @click="open = true"
  />
  <SearchPalette v-model:open="open" />
</template>
