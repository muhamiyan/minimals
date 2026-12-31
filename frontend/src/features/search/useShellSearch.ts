import { computed, onScopeDispose, ref, type ComputedRef } from 'vue'
import { useRouter, type RouteLocationRaw } from 'vue-router'
import { useI18n } from 'vue-i18n'

import { useAccountStore, type AdminUser } from '@/features/account/store'
import { useAuthStore } from '@/features/auth/store'
import type {
  SearchEntry,
  ShellSearchProvider,
} from '@/shared/shell/search/types'
import type { ShellNavItem } from '@/shared/shell/types'

const SEARCH_DEBOUNCE_MS = 250
const DOC_RESULTS = 50

export function useShellSearch(
  navItems: ComputedRef<ShellNavItem[]>,
): ShellSearchProvider {
  const router = useRouter()
  const { t } = useI18n()
  const auth = useAuthStore()
  const account = useAccountStore()

  const isAdmin = computed(() => auth.user?.appRole === 'admin')
  const users = ref<AdminUser[]>([])
  const loading = ref(false)

  let requestId = 0
  let timer: ReturnType<typeof setTimeout> | null = null

  async function loadUsers(query: string): Promise<void> {
    if (!isAdmin.value) return
    const current = ++requestId
    loading.value = true
    const rows = await account.searchUsers(query, DOC_RESULTS)
    if (current !== requestId) return
    users.value = rows
    loading.value = false
  }

  function onOpen(): void {
    if (!isAdmin.value) return
    void account.fetchRoles()
    void loadUsers('')
  }

  function onQueryChange(query: string): void {
    if (timer) clearTimeout(timer)
    timer = setTimeout(() => void loadUsers(query.trim()), SEARCH_DEBOUNCE_MS)
  }

  function onClose(): void {
    if (timer) clearTimeout(timer)
    timer = null
  }

  onScopeDispose(() => {
    if (timer) clearTimeout(timer)
  })

  const entries = computed<SearchEntry[]>(() => {
    const list: SearchEntry[] = []

    const addNavEntry = (item: ShellNavItem, parents: string[] = []) => {
      const isList = item.key === 'Users'
      list.push({
        id: `nav:${item.key}`,
        group: isList ? 'List' : 'Page',
        groupLabel: isList
          ? t('search.groups.list')
          : t('search.groups.page'),
        label: item.label,
        keywords: [item.key, ...parents],
        action: () => {
          void router.push(item.route as RouteLocationRaw)
        },
      })
      for (const child of item.children ?? []) {
        addNavEntry(child, [...parents, item.label])
      }
    }

    for (const item of navItems.value) addNavEntry(item)

    if (!isAdmin.value) return list

    list.push({
      id: 'create:user',
      group: 'Create',
      groupLabel: t('search.groups.create'),
      label: t('account.addUser'),
      keywords: ['new', 'create', 'user'],
      action: () => {
        void router.push({ name: 'Users', query: { new: '1' } })
      },
    })

    for (const user of users.value) {
      list.push({
        id: `user:${user.id}`,
        group: 'Docs',
        groupLabel: t('search.groups.docs'),
        label: user.fullName || user.username,
        description: user.email,
        badge: t('account.columns.user'),
        schema: 'User',
        schemaLabel: t('account.columns.user'),
        keywords: [user.username, user.email, user.appRole ?? ''],
        action: () => {
          void router.push({ name: 'UserDetail', params: { id: user.id } })
        },
      })
    }

    for (const role of account.roles) {
      list.push({
        id: `role:${role.id}`,
        group: 'Docs',
        groupLabel: t('search.groups.docs'),
        label: role.name,
        badge: t('account.roleNames'),
        schema: 'Role',
        schemaLabel: t('account.roleNames'),
        keywords: ['group', 'role'],
        action: () => {
          void router.push({ name: 'Users', query: { role: role.name } })
        },
      })
    }

    return list
  })

  return {
    entries,
    loading: computed(() => loading.value),
    onOpen,
    onClose,
    onQueryChange,
  }
}

