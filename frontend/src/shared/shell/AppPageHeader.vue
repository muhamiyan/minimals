<script setup lang="ts">
import { computed, useSlots } from 'vue'
import { RouterLink, useRoute, type RouteLocationRaw } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { Button, PageHeader, PageHeaderMobile } from 'frappe-ui'

import { pageTitleMap } from '@/app/pageTitles'
import { brand } from '@/shared/brand'
import { useMediaQuery } from '@/shared/composables/useMediaQuery'

import { openMobileMenu } from './mobile-menu'
import PageHeaderNavGroup from './PageHeaderNavGroup.vue'
import ShellSearch from './ShellSearch.vue'
import { sidebarVisible, toggleSidebar } from './shell-state'

const props = defineProps<{
  /** Overrides the header title (desktop) and the centered title (mobile). */
  title?: string
  /** Optional parent crumb shown as `Parent / Title` on desktop. */
  parent?: { label: string; route: RouteLocationRaw }
}>()

const route = useRoute()
const { t, te } = useI18n()
const slots = useSlots()
const isDesktop = useMediaQuery('(min-width: 640px)')

const pageTitle = computed(() => {
  if (props.title) return props.title
  const name = String(route.name ?? '')
  const titleKey = `route.${name}.title`
  if (name && te(titleKey)) return t(titleKey)
  const entry = name ? pageTitleMap[name] : undefined
  if (entry) return t(entry)
  return typeof route.meta.title === 'string' ? route.meta.title : brand.name
})
</script>

<template>
  <PageHeader v-if="isDesktop">
    <div class="me-auto flex min-w-0 flex-1 items-center gap-3 overflow-hidden">
      <Button
        v-if="!sidebarVisible"
        variant="ghost"
        icon="lucide-chevrons-right"
        :label="t('menu.showSidebar')"
        :tooltip="t('menu.showSidebar')"
        @click="toggleSidebar(true)"
      />

      <PageHeaderNavGroup />

      <div class="flex min-w-0 items-center gap-2">
        <div class="flex min-w-0 items-center whitespace-nowrap leading-tighter">
          <template v-if="parent">
            <RouterLink
              :to="parent.route"
              class="rounded-4 px-0.5 py-1 text-lg-medium text-ink-gray-5 hover:text-ink-gray-7"
            >
              {{ parent.label }}
            </RouterLink>
            <span class="mx-0.5 text-base text-ink-gray-4" aria-hidden="true">
              /
            </span>
          </template>
          <h1 class="min-w-0">
            <span
              class="block select-none truncate text-lg-semibold text-ink-gray-9"
            >
              {{ pageTitle }}
            </span>
          </h1>
        </div>
        <slot name="leading" />
      </div>

      <div class="flex min-w-0 items-center gap-3">
        <slot name="left" />
      </div>
    </div>

    <div class="ms-auto flex flex-shrink-0 items-stretch gap-2">
      <slot v-if="!slots.actions" />
      <slot v-else name="actions" />
    </div>
  </PageHeader>

  <PageHeaderMobile v-else :title="pageTitle">
    <template #prefix>
      <div class="flex items-center gap-1">
        <Button
          variant="ghost"
          icon="lucide-panel-left"
          :label="t('menu.menu')"
          :tooltip="t('tooltip.menu')"
          @click="openMobileMenu()"
        />
        <ShellSearch />
      </div>
    </template>
    <template v-if="slots['mobile-actions']" #suffix>
      <slot name="mobile-actions" />
    </template>
    <template v-else-if="slots.suffix" #suffix>
      <slot name="suffix" />
    </template>
  </PageHeaderMobile>
</template>
