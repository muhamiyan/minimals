<script setup lang="ts">
import { computed, h, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import {
  Avatar,
  DesktopShell,
  MobileNavItem,
  MobileShell,
  SidebarHeader,
  SidebarItem,
} from 'frappe-ui'

import { useAuthStore } from '@/features/auth/store'
import ForbiddenDialog from '@/shared/components/ForbiddenDialog.vue'
import BrandLogo from '@/shared/components/BrandLogo.vue'
import HorizontalResizer from '@/shared/shell/HorizontalResizer.vue'
import MobileBottomNav from '@/shared/shell/MobileBottomNav.vue'
import MobileMenuSheet from '@/shared/shell/MobileMenuSheet.vue'
import ShellSidebar from '@/shared/shell/ShellSidebar.vue'
import { provideShellSearch } from '@/shared/shell/search/provider'
import {
  sidebarVisible,
  sidebarWidth,
  toggleSidebar,
} from '@/shared/shell/shell-state'
import type { ShellNavItem } from '@/shared/shell/types'
import { useMediaQuery } from '@/shared/composables/useMediaQuery'
import { brand } from '@/shared/brand'
import { useShellSearch } from '@/features/search/useShellSearch'
import { useMenuStore } from './menuStore'
import { mobileNavItems, type NavItem } from './navigation'
import ThemeSwitcher from './ThemeSwitcher.vue'
import UserSettingsDialog from './UserSettingsDialog.vue'

const SIDEBAR_MIN_WIDTH = 176
const SIDEBAR_MAX_WIDTH = 480

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const menu = useMenuStore()
const { t } = useI18n()

watch(
  () => auth.user?.id,
  (userId) => {
    if (userId) menu.fetchPreference()
    else menu.reset()
  },
  { immediate: true },
)

const isFullscreen = computed(
  () => route.meta.fullscreen === true || route.query.fullscreen === '1',
)

const isDesktop = useMediaQuery('(min-width: 640px)')

const displayName = computed(() => auth.user?.fullName || auth.user?.email || '')

const settingsOpen = ref(false)
const settingsTab = ref('profile')
const isResizingSidebar = ref(false)

function openSettings(tab: 'profile' | 'preferences' = 'profile') {
  settingsTab.value = tab
  settingsOpen.value = true
}

const headerMenu = computed(() => [
  {
    group: t('menu.theme'),
    options: [
      {
        label: t('menu.theme'),
        slots: { label: () => h(ThemeSwitcher) },
      },
    ],
  },
  {
    label: t('menu.settings'),
    icon: 'lucide-settings',
    onClick: () => openSettings(),
  },
  { label: t('menu.logout'), icon: 'lucide-log-out', onClick: onLogout },
])

// The shell components take resolved rows: labels are translated here and the
// active state follows the route name (nav keys mirror route names, child
// routes opt in via `activeNames`).
function isNavActive(item: NavItem): boolean {
  const name = String(route.name)
  return (
    name === item.key ||
    (item.activeNames?.includes(name) ?? false) ||
    (item.children?.some((child) => isNavActive(child)) ?? false)
  )
}

function toShellNavItem(item: NavItem, labelKey = item.labelKey): ShellNavItem {
  const entry: ShellNavItem = {
    key: item.key,
    label: t(labelKey),
    icon: item.icon,
    route: item.route,
    active: isNavActive(item),
  }
  if (item.children?.length) {
    entry.children = item.children.map((child) => toShellNavItem(child))
  }
  return entry
}

const menuItems = computed<ShellNavItem[]>(() =>
  menu.items.map((item) => toShellNavItem(item)),
)
const tabItems = computed<ShellNavItem[]>(() =>
  mobileNavItems(menu.items).map((item) =>
    toShellNavItem(item, item.mobileLabelKey ?? item.labelKey),
  ),
)

provideShellSearch(useShellSearch(menuItems))

async function onLogout() {
  await auth.logout()
  await router.replace('/login')
}
</script>

<template>
  <router-view v-if="isFullscreen" />

  <DesktopShell
    v-else-if="isDesktop"
    :scroll="route.meta.scroll !== false"
    :style="{ '--w-sidebar': `${sidebarWidth}px` }"
  >
    <template #sidebar>
      <Transition name="sidebar">
        <!-- The sidebar eases width changes, which would trail a drag. -->
        <ShellSidebar
          v-show="sidebarVisible"
          :items="menuItems"
          :collapsible="false"
          width="var(--w-sidebar)"
          class="flex-shrink-0 whitespace-nowrap"
          :style="isResizingSidebar ? { transition: 'none' } : undefined"
        >
          <template #header>
            <SidebarHeader
              :title="brand.name"
              :subtitle="displayName"
              :menu-items="headerMenu"
            >
              <template #prefix>
                <BrandLogo size="fill" :alt="brand.name">
                  <div
                    class="flex h-full w-full items-center justify-center bg-surface-gray-4 text-ink-gray-7"
                  >
                    {{ brand.name.charAt(0).toUpperCase() }}
                  </div>
                </BrandLogo>
              </template>
            </SidebarHeader>
          </template>
          <template #footer>
            <SidebarItem
              :label="t('menu.hideSidebar')"
              @click="toggleSidebar(false)"
            >
              <template #prefix>
                <span
                  class="lucide-chevrons-left size-4 text-ink-gray-6"
                  aria-hidden="true"
                />
              </template>
            </SidebarItem>
          </template>
        </ShellSidebar>
      </Transition>
      <HorizontalResizer
        v-if="sidebarVisible"
        :initial-x="sidebarWidth"
        :min-x="SIDEBAR_MIN_WIDTH"
        :max-x="SIDEBAR_MAX_WIDTH"
        grows-to="right"
        :label="t('menu.resizeSidebar')"
        @resize="(width: number) => (sidebarWidth = width)"
        @resizing="(resizing: boolean) => (isResizingSidebar = resizing)"
      />
    </template>

    <router-view />
  </DesktopShell>

  <MobileShell v-else>
    <router-view />

    <template #nav>
      <MobileBottomNav :items="tabItems">
        <MobileNavItem
          :label="t('settings.profile.title')"
          :active="settingsOpen"
          @click="openSettings('profile')"
        >
          <template #default="{ active }">
            <Avatar
              :label="displayName"
              size="md"
              shape="circle"
              :class="active ? 'ring-2 ring-outline-gray-4' : ''"
            />
          </template>
        </MobileNavItem>
      </MobileBottomNav>
    </template>
  </MobileShell>

  <MobileMenuSheet :items="menuItems" :title="t('menu.menu')">
    <template #header>
      <SidebarHeader
        :title="brand.name"
        :subtitle="displayName"
        :menu-items="headerMenu"
      >
        <template #prefix>
          <BrandLogo size="fill" :alt="brand.name">
            <div
              class="flex h-full w-full items-center justify-center bg-surface-gray-4 text-ink-gray-7"
            >
              {{ brand.name.charAt(0).toUpperCase() }}
            </div>
          </BrandLogo>
        </template>
      </SidebarHeader>
    </template>
  </MobileMenuSheet>

  <UserSettingsDialog
    v-model:open="settingsOpen"
    v-model:tab="settingsTab"
    @logout="onLogout"
  />
  <ForbiddenDialog />
</template>

<style scoped>
.sidebar-enter-from,
.sidebar-leave-to {
  opacity: 0;
  transform: translateX(calc(-1 * var(--w-sidebar)));
  width: 0px;
}

.sidebar-enter-to,
.sidebar-leave-from {
  opacity: 1;
  transform: translateX(0px);
  width: var(--w-sidebar);
}

.sidebar-enter-active,
.sidebar-leave-active {
  transition: all 150ms ease-out;
}
</style>
