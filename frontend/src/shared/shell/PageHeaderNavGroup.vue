<script setup lang="ts">
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { Button } from 'frappe-ui'

import ShellSearch from './ShellSearch.vue'
import { useRouterHistory } from './useRouterHistory'

const router = useRouter()
const { t } = useI18n()
const { canGoBack, canGoForward } = useRouterHistory()
</script>

<template>
  <div class="flex items-center gap-1">
    <ShellSearch />
    <Button
      icon="lucide-chevron-left"
      variant="ghost"
      :disabled="!canGoBack"
      :label="t('menu.back')"
      :tooltip="t('menu.back')"
      @click="router.back()"
    />
    <Button
      icon="lucide-chevron-right"
      variant="ghost"
      :disabled="!canGoForward"
      :label="t('menu.forward')"
      :tooltip="t('menu.forward')"
      @click="router.forward()"
    />
  </div>
</template>
