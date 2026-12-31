import { defineStore } from 'pinia'
import { ref } from 'vue'

import { i18n } from '@/app/i18n'
import { api, collectAllPages, getErrorMessage } from '@/shared/api'

export interface TemplateLine {
  id: string
  lineOrder: number
  position: string
  formula: string
  description: string | null
  accountId: string | null
  accountHint: string | null
}

export interface TemplateTag {
  id: string
  tag: string
}

export interface Template {
  id: string
  name: string
  category: string
  cashFlowCategory: string | null
  templateType: string
  description: string | null
  isSystem: boolean
  active: boolean
  version: number
  usageCount: number
  lastUsedAt: string | null
  createdOn: string | null
  changedOn: string | null
  lines: TemplateLine[]
  tags: TemplateTag[]
}

export interface TemplateListItem {
  id: string
  name: string
  category: string
  cashFlowCategory: string | null
  templateType: string
  description: string | null
  isSystem: boolean
  active: boolean
  version: number
  usageCount: number
  lastUsedAt: string | null
  createdOn: string | null
  changedOn: string | null
}

export interface TemplatePayload {
  name: string
  category: string
  cashFlowCategory?: string | null
  templateType?: string
  description?: string | null
  active?: boolean
  lines: Array<{
    lineOrder: number
    position: string
    formula: string
    description?: string | null
    accountId?: string | null
    accountHint?: string | null
  }>
}

export interface TemplateQuery {
  search?: string
  category?: string
  active?: boolean
  page?: number
  perPage?: number
}

export interface TemplatePage {
  items: TemplateListItem[]
  total: number
  page: number
  perPage: number
}

export const useTemplatesStore = defineStore('templates', () => {
  const items = ref<TemplateListItem[]>([])
  const total = ref(0)
  const page = ref(1)
  const perPage = ref(20)
  const loading = ref(false)
  const error = ref('')
  const defaultsApplied = ref(false)

  async function list(query: TemplateQuery = {}): Promise<boolean> {
    error.value = ''
    loading.value = true
    try {
      const params: Record<string, string | number | boolean> = {
        page: query.page ?? 1,
        per_page: query.perPage ?? perPage.value,
      }
      if (query.search) params.search = query.search
      if (query.category) params.category = query.category
      if (query.active !== undefined) params.active = query.active
      const { data } = await api.get('/templates', { params })
      items.value = data.items
      total.value = data.total
      page.value = data.page
      perPage.value = data.perPage
      return true
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('templates.errors.loadTemplate'))
      return false
    } finally {
      loading.value = false
    }
  }

  async function listAll(query: TemplateQuery = {}): Promise<boolean> {
    const all = await collectAllPages<TemplateListItem>(
      (page, perPage) => list({ ...query, page, perPage }),
      () => ({ items: items.value, total: total.value }),
    )
    if (all === null) return false
    items.value = all
    return true
  }

  async function getTemplate(id: string): Promise<Template | null> {
    error.value = ''
    try {
      const { data } = await api.get(`/templates/${id}`)
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('templates.errors.loadTemplate'))
      return null
    }
  }

  async function createTemplate(
    payload: TemplatePayload,
  ): Promise<Template | null> {
    error.value = ''
    try {
      const { data } = await api.post('/templates', payload)
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('templates.errors.saveTemplate'))
      return null
    }
  }

  async function updateTemplate(
    id: string,
    payload: TemplatePayload,
  ): Promise<Template | null> {
    error.value = ''
    try {
      const { data } = await api.patch(`/templates/${id}`, payload)
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('templates.errors.updateTemplate'))
      return null
    }
  }

  async function fetchDefaultsStatus(): Promise<void> {
    try {
      const { data } = await api.get('/templates/defaults/status')
      defaultsApplied.value = !!data.applied
    } catch {
      defaultsApplied.value = false
    }
  }

  async function installDefaults(): Promise<{
    templatesCreated: number
    templatesSkipped: number
  } | null> {
    error.value = ''
    try {
      const { data } = await api.post('/templates/defaults/apply')
      defaultsApplied.value = true
      await list({ page: 1, perPage: perPage.value })
      return data
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('templates.errors.saveTemplate'))
      return null
    }
  }

  async function deleteTemplate(id: string): Promise<boolean> {
    error.value = ''
    try {
      await api.delete(`/templates/${id}`)
      return true
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('templates.errors.deleteTemplate'))
      return false
    }
  }

  async function fetchAllTemplates(
    query: TemplateQuery = {},
  ): Promise<TemplateListItem[]> {
    const all: TemplateListItem[] = []
    let current = 1
    try {
      while (true) {
        const params: Record<string, string | number | boolean> = {
          page: current,
          per_page: 200,
        }
        if (query.search) params.search = query.search
        if (query.category) params.category = query.category
        if (query.active !== undefined) params.active = query.active
        const { data } = await api.get('/templates', { params })
        const rows: TemplateListItem[] = data.items ?? []
        all.push(...rows)
        if (!rows.length || all.length >= (data.total ?? 0)) break
        current += 1
      }
    } catch (e: any) {
      error.value = getErrorMessage(e, i18n.global.t('templates.errors.loadTemplate'))
    }
    return all
  }

  return {
    items,
    total,
    page,
    perPage,
    loading,
    error,
    list,
    listAll,
    fetchAllTemplates,
    fetchDefaultsStatus,
    getTemplate,
    createTemplate,
    updateTemplate,
    installDefaults,
    deleteTemplate,
    defaultsApplied,
  }
})

