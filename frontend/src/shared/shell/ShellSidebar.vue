<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Sidebar, SidebarCollapseToggle, SidebarItem } from 'frappe-ui'

import type { ShellNavItem } from './types'

const props = withDefaults(
  defineProps<{
    items: ShellNavItem[]
    collapsible?: boolean
    width?: string
  }>(),
  { collapsible: true },
)

const collapsed = defineModel<boolean>('collapsed', { default: false })
const openGroup = ref('')

const activeGroupKey = computed(
  () => props.items.find((item) => item.children?.length && item.active)?.key ?? '',
)

// Re-open the active group on navigation; routes without a group close the
// previous one, keeping a single-open accordion.
const activeSignature = computed(() =>
  props.items
    .flatMap((item) => [item, ...(item.children ?? [])])
    .filter((item) => item.active)
    .map((item) => item.key)
    .join('|'),
)

watch(
  activeSignature,
  () => {
    openGroup.value = activeGroupKey.value
  },
  { immediate: true },
)

function toggleGroup(key: string) {
  openGroup.value = openGroup.value === key ? '' : key
}
</script>

<template>
  <Sidebar
    v-model:collapsed="collapsed"
    :collapsible="collapsible"
    :width="width"
    class="border-r"
  >
    <!-- The header is app-specific (brand, avatar menu), so it arrives through
         the slot and lands as the first Sidebar child. -->
    <slot name="header" />

    <div class="flex-1 space-y-0.5 overflow-y-auto px-2 pb-2">
      <template v-for="item in items" :key="item.key">
        <div v-if="item.children?.length" class="mt-2 flex flex-col">
          <button
            type="button"
            class="flex h-7 w-full min-w-0 items-center gap-2 rounded-4 px-2 text-sm leading-tighter text-ink-gray-6 transition-colors hover:bg-surface-gray-2 focus-visible:ring-0 focus-visible:focus-ring"
            :aria-expanded="openGroup === item.key"
            @click="toggleGroup(item.key)"
          >
            <span
              :class="item.icon"
              class="size-4 shrink-0 text-ink-gray-6"
              aria-hidden="true"
            />
            <span class="truncate">{{ item.label }}</span>
            <span
              class="lucide-chevron-right size-4 shrink-0 text-ink-gray-5 transition-transform"
              :class="{ 'rotate-90': openGroup === item.key }"
              aria-hidden="true"
            />
          </button>
          <div
            v-show="openGroup === item.key"
            class="flex flex-col gap-0.5"
          >
            <SidebarItem
              v-for="child in item.children"
              :key="child.key"
              class="[&>a]:pl-6 [&>button]:pl-6"
              :label="child.label"
              :route="child.route"
              :active="child.active"
            />
          </div>
        </div>
        <SidebarItem
          v-else
          :label="item.label"
          :icon="item.icon"
          :route="item.route"
          :active="item.active"
        />
      </template>
    </div>

    <div class="space-y-0.5 px-2 pb-2">
      <slot name="footer" />
      <SidebarCollapseToggle v-if="collapsible" />
    </div>
  </Sidebar>
</template>
