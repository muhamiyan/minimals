import { defineStore } from 'pinia'
import { ref } from 'vue'

import { api, getErrorMessage } from '@/shared/api'
import { i18n } from '@/app/i18n'

export interface AdminUser {
  id: string
  email: string
  username: string
  fullName: string
  appRole: string | null
  roles: string[]
  isActive: boolean
  createdOn: string | null
}

export interface AccountRole {
  id: string
  name: string
}

export interface UserPage {
  items: AdminUser[]
  total: number
  page: number
  perPage: number
}

export interface UserQuery {
  search?: string
  appRole?: string
  isActive?: boolean
  role?: string
  sort?: string
  order?: 'asc' | 'desc'
  page?: number
  perPage?: number
}

const EXPORT_PAGE_SIZE = 200

function userParams(query: UserQuery): Record<string, string | number | boolean> {
  const params: Record<string, string | number | boolean> = {
    page: query.page ?? 1,
    per_page: query.perPage ?? 20,
  }
  if (query.search) params.search = query.search
  if (query.appRole) params.appRole = query.appRole
  if (query.isActive !== undefined) params.isActive = query.isActive
  if (query.role) params.role = query.role
  if (query.sort) params.sort = query.sort
  if (query.order) params.order = query.order
  return params
}

export interface UserUpdatePayload {
  fullName?: string
  appRole?: string
  isActive?: boolean
  roleNames?: string[]
}

export interface UserCreatePayload {
  email: string
  username: string
  password: string
  fullName: string
  appRole: string
  roleNames: string[]
}

export const useAccountStore = defineStore('account', () => {
  const items = ref<AdminUser[]>([])
  const total = ref(0)
  const page = ref(1)
  const perPage = ref(20)
  const loading = ref(false)
  const error = ref('')
  const roles = ref<AccountRole[]>([])
  const rolesLoaded = ref(false)
  const currentUser = ref<AdminUser | null>(null)

  async function countUsers(query: UserQuery = {}): Promise<number> {
    try {
      const { data } = await api.get<UserPage>('/account/users', {
        params: userParams({ ...query, page: 1, perPage: 1 }),
      })
      return data.total ?? 0
    } catch {
      return 0
    }
  }

  let fetchGeneration = 0

  async function fetchUsers(query: UserQuery = {}): Promise<boolean> {
    const generation = ++fetchGeneration
    loading.value = true
    error.value = ''
    try {
      const params = userParams({
        ...query,
        page: query.page ?? page.value,
        perPage: query.perPage ?? perPage.value,
      })
      const { data } = await api.get<UserPage>('/account/users', { params })
      if (generation !== fetchGeneration) return false
      items.value = data.items ?? []
      total.value = data.total ?? 0
      page.value = data.page ?? 1
      perPage.value = data.perPage ?? 20
      return true
    } catch (e: any) {
      if (generation !== fetchGeneration) return false
      error.value = getErrorMessage(
        e,
        i18n.global.t('account.errors.loadUsersFailed'),
      )
      return false
    } finally {
      if (generation === fetchGeneration) loading.value = false
    }
  }

  /** Pages through every match without touching the list's own state. */
  async function fetchAllUsers(query: UserQuery = {}): Promise<AdminUser[]> {
    const all: AdminUser[] = []
    let currentPage = 1
    try {
      while (true) {
        const { data } = await api.get<UserPage>('/account/users', {
          params: userParams({
            ...query,
            page: currentPage,
            perPage: EXPORT_PAGE_SIZE,
          }),
        })
        const items = data.items ?? []
        all.push(...items)
        if (!items.length || all.length >= (data.total ?? 0)) break
        currentPage += 1
      }
      return all
    } catch (e: any) {
      error.value = getErrorMessage(
        e,
        i18n.global.t('account.errors.loadUsersFailed'),
      )
      return []
    }
  }

  /** Search users for the command palette without touching the list state. */
  async function searchUsers(
    search: string,
    perPage = 50,
  ): Promise<AdminUser[]> {
    try {
      const { data } = await api.get<UserPage>('/account/users', {
        params: userParams({ search: search || undefined, page: 1, perPage }),
      })
      return data.items ?? []
    } catch {
      return []
    }
  }

  async function fetchUser(id: string): Promise<boolean> {
    loading.value = true
    error.value = ''
    try {
      const { data } = await api.get<AdminUser>(`/account/users/${id}`)
      currentUser.value = data
      return true
    } catch (e: any) {
      currentUser.value = null
      error.value = getErrorMessage(
        e,
        i18n.global.t('account.errors.loadUserFailed'),
      )
      return false
    } finally {
      loading.value = false
    }
  }

  async function fetchRoles(): Promise<void> {
    if (rolesLoaded.value) return
    try {
      const { data } = await api.get<{ items: AccountRole[] }>('/account/roles')
      roles.value = data.items ?? []
      rolesLoaded.value = true
    } catch {
      roles.value = []
    }
  }

  async function updateUser(
    id: string,
    payload: UserUpdatePayload,
  ): Promise<AdminUser | null> {
    error.value = ''
    try {
      const { data } = await api.patch<AdminUser>(`/account/users/${id}`, payload)
      const index = items.value.findIndex((user) => user.id === id)
      if (index !== -1) items.value.splice(index, 1, data)
      if (currentUser.value?.id === id) currentUser.value = data
      return data
    } catch (e: any) {
      error.value = getErrorMessage(
        e,
        i18n.global.t('account.errors.updateUserFailed'),
      )
      return null
    }
  }

  async function createUser(
    payload: UserCreatePayload,
  ): Promise<AdminUser | null> {
    error.value = ''
    try {
      const { data } = await api.post<AdminUser>('/account/users', payload)
      return data
    } catch (e: any) {
      error.value = getErrorMessage(
        e,
        i18n.global.t('account.errors.createUserFailed'),
      )
      return null
    }
  }

  async function resetPassword(id: string, password: string): Promise<boolean> {
    error.value = ''
    try {
      await api.patch(`/account/users/${id}/password`, { newPassword: password })
      return true
    } catch (e: any) {
      error.value = getErrorMessage(
        e,
        i18n.global.t('account.errors.resetPasswordFailed'),
      )
      return false
    }
  }

  return {
    items,
    total,
    page,
    perPage,
    loading,
    error,
    roles,
    rolesLoaded,
    currentUser,
    countUsers,
    fetchUsers,
    fetchAllUsers,
    searchUsers,
    fetchUser,
    fetchRoles,
    createUser,
    updateUser,
    resetPassword,
  }
})
