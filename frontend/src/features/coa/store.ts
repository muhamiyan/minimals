import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import { api, getErrorMessage } from '@/shared/api'
import { i18n } from '@/app/i18n'

export interface Account {
  id: string
  accountCode: string
  name: string
  accountType: string
  normalBalance: string
  parentId: string | null
  level: number
  isHeader: boolean
  isPermanent: boolean
  active: boolean
  createdOn: string | null
  changedOn: string | null
  children: Account[]
  balance: string
}

export interface AccountPayload {
  accountCode: string
  name: string
  accountType: string
  normalBalance: string
  parentId?: string | null
  isHeader?: boolean
  isPermanent?: boolean
  active?: boolean
}

export const useCoaStore = defineStore('coa', () => {
  async function fetchNextAccountCode(parentId: string): Promise<string | null> {
    try {
      const { data } = await api.get<{ accountCode: string }>(
        '/coa/accounts/next-code',
        { params: { parentId } },
      )
      return data.accountCode
    } catch {
      return null
    }
  }

  const tree = ref<Account[]>([])
  const accounts = ref<Account[]>([])
  const loading = ref(false)
  const error = ref('')
  const defaultStatus = ref<boolean | null>(null)
  const defaultApplied = ref(false)

  async function fetchTree(): Promise<boolean> {
    error.value = ''
    loading.value = true
    try {
      const { data } = await api.get('/coa/accounts/tree')
      tree.value = data.items
      return true
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('coa.errors.loadAccounts'))
      return false
    } finally {
      loading.value = false
    }
  }

  async function fetchAccounts(): Promise<boolean> {
    error.value = ''
    try {
      const all: Account[] = []
      let page = 1
      let total = Infinity
      while (all.length < total) {
        const { data } = await api.get('/coa/accounts', {
          params: { page, per_page: 200 },
        })
        total = data.total
        all.push(...data.items)
        if (data.items.length === 0) break
        page += 1
      }
      accounts.value = all
      return true
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('coa.errors.loadAccounts'))
      return false
    }
  }

  const accountOptions = computed(() =>
    accounts.value
      .filter((a) => a.active && !a.isHeader)
      .map((a) => ({
        label: `${a.accountCode} — ${a.name}`,
        value: a.id,
      })),
  )

  async function createAccount(payload: AccountPayload): Promise<Account | null> {
    error.value = ''
    try {
      const { data } = await api.post('/coa/accounts', payload)
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('coa.errors.saveAccount'))
      return null
    }
  }

  async function updateAccount(
    id: string,
    payload: Partial<AccountPayload>,
  ): Promise<Account | null> {
    error.value = ''
    try {
      const { data } = await api.patch(`/coa/accounts/${id}`, payload)
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('coa.errors.updateAccount'))
      return null
    }
  }

  async function deleteAccount(id: string): Promise<boolean> {
    error.value = ''
    try {
      await api.delete(`/coa/accounts/${id}`)
      return true
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('coa.errors.deleteAccount'))
      return false
    }
  }

  async function fetchDefaultStatus(): Promise<void> {
    try {
      const { data } = await api.get('/coa/accounts/defaults/status')
      defaultStatus.value = !!data.canApply
      defaultApplied.value = !!data.applied
    } catch {
      defaultStatus.value = null
    }
  }

  async function applyDefault(): Promise<{
    created: number
    skipped: number
    bridgesFilled: number
    templatesCreated: number
    templatesSkipped: number
  } | null> {
    error.value = ''
    try {
      const { data } = await api.post('/coa/accounts/defaults/apply')
      defaultStatus.value = false
      defaultApplied.value = true
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('coa.errors.applyDefault'))
      return null
    }
  }

  return {
    tree,
    accounts,
    accountOptions,
    loading,
    error,
    fetchTree,
    fetchAccounts,
    fetchNextAccountCode,
    createAccount,
    updateAccount,
    deleteAccount,
    applyDefault,
    defaultStatus,
    defaultApplied,
    fetchDefaultStatus,
  }
})
