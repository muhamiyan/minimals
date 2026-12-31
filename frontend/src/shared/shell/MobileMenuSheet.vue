<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { RouterLink, type RouteLocationRaw } from 'vue-router'
import { BottomSheet, Icon, ItemListRow } from 'frappe-ui'

import { useMediaQuery } from '../composables/useMediaQuery'
import { mobileMenuOpen } from './mobile-menu'
import type { ShellNavItem } from './types'

const props = defineProps<{
  items: ShellNavItem[]
  title: string
}>()

const isDesktop = useMediaQuery('(min-width: 640px)')
const openGroup = ref('')
const iconClasses = 'size-5 shrink-0 text-ink-gray-5'

// An imported ref is not assignable in compiled templates, so the sheet binds
// through a writable computed instead.
const open = computed({
  get: () => mobileMenuOpen.value,
  set: (value: boolean) => {
    mobileMenuOpen.value = value
  },
})

watch(open, (isOpen) => {
  if (!isOpen) return
  openGroup.value =
    props.items.find((item) => item.children?.length && item.active)?.key ?? ''
})

// The sheet unmounts above the breakpoint; drop the flag so it does not pop
// back open when the viewport returns to mobile.
watch(isDesktop, (desktop) => {
  if (desktop) mobileMenuOpen.value = false
})

function toggleGroup(key: string) {
  openGroup.value = openGroup.value === key ? '' : key
}

function close() {
  mobileMenuOpen.value = false
}

function routeOf(item: ShellNavItem): RouteLocationRaw {
  return item.route as RouteLocationRaw
}
</script>

<template>
  <BottomSheet v-if="!isDesktop" v-model:open="open" :title="title">
    <div
      class="flex flex-col gap-2 px-2 pb-[max(env(safe-area-inset-bottom),1rem)]"
    >
      <slot name="header" />
      <nav class="flex flex-col gap-0.5" :aria-label="title">
        <template v-for="item in props.items" :key="item.key">
          <ItemListRow
            v-if="item.children?.length"
            as="button"
            type="button"
            size="lg"
            class="text-start"
            :active="item.active"
            :aria-expanded="openGroup === item.key"
            @click="toggleGroup(item.key)"
          >
            <template #prefix>
              <Icon :icon="item.icon" :class="iconClasses" />
            </template>
            <span class="block truncate">{{ item.label }}</span>
            <template #suffix>
              <Icon
                v-if="openGroup === item.key"
                icon="lucide-chevron-down"
                class="size-4 text-ink-gray-4"
              />
              <Icon
                v-else
                icon="lucide-chevron-right"
                class="size-4 text-ink-gray-4 rtl-rotate-180"
              />
            </template>
          </ItemListRow>
          <ItemListRow
            v-else
            :as="RouterLink"
            :to="routeOf(item)"
            size="lg"
            :active="item.active"
            @click="close"
          >
            <template #prefix>
              <Icon :icon="item.icon" :class="iconClasses" />
            </template>
            <span class="block truncate">{{ item.label }}</span>
          </ItemListRow>

          <template v-if="item.children?.length && openGroup === item.key">
            <ItemListRow
              v-for="child in item.children"
              :key="child.key"
              :as="RouterLink"
              :to="routeOf(child)"
              size="lg"
              :active="child.active"
              @click="close"
            >
              <template #prefix>
                <span :class="iconClasses" aria-hidden="true" />
              </template>
              <span class="block truncate">{{ child.label }}</span>
            </ItemListRow>
          </template>
        </template>
      </nav>
    </div>
  </BottomSheet>
</template>
