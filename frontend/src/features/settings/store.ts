import { defineStore } from 'pinia'
import { ref } from 'vue'

import { api, getErrorMessage } from '@/shared/api'
import { applyDateFormat, applyMoneyConfig } from '@/shared/format'
import type { FiscalPeriodOption, FiscalSettings } from '@/shared/fiscal'
import { i18n } from '@/app/i18n'

export interface CompanyConfig {
  id: string | null
  companyName: string
  address: string | null
  phone: string | null
  email: string | null
  nitku: string | null
  fiscalYearStartMonth: number
  fiscalYearRequired: boolean
  currencyCode: string
  moneyFractionDigits: number
  roundingMode: string
  dateFormat: string
  industry: string | null
  receivableAccountId: string | null
  payableAccountId: string | null
  outputTaxAccountId: string | null
  inputTaxAccountId: string | null
  defaultInventoryAccountId: string | null
  defaultCogsAccountId: string | null
  defaultSalesAccountId: string | null
  defaultCashAccountId: string | null
  retainedEarningsAccountId: string | null
  createdOn: string | null
  changedOn: string | null
}

export type CompanyPayload = Partial<Omit<CompanyConfig, 'id' | 'createdOn' | 'changedOn'>>

export interface CompanyPrintProfile {
  companyName: string
  address: string | null
  phone: string | null
  email: string | null
}

export interface FiscalPeriod {
  id: string
  name: string
  startDate: string
  endDate: string
  status: 'OPEN' | 'CLOSED'
  closedAt: string | null
  closedBy: string | null
  closingTransactionId: string | null
  createdOn: string | null
}

export interface FiscalPeriodPayload {
  name?: string
  startDate?: string
  endDate?: string
}

export const useSettingsStore = defineStore('settings', () => {
  const config = ref<CompanyConfig | null>(null)
  const printProfile = ref<CompanyPrintProfile | null>(null)
  const loading = ref(false)
  const error = ref('')

  async function fetchConfig(): Promise<boolean> {
    error.value = ''
    loading.value = true
    try {
      const { data } = await api.get('/company')
      config.value = data
      applyMoneyConfig({
        currencyCode: data.currencyCode,
        fractionDigits: data.moneyFractionDigits,
        roundingMode: data.roundingMode,
      })
      applyDateFormat({ dateFormat: data.dateFormat })
      return true
    } catch (e: any) {
      error.value = getErrorMessage(
        e,
        i18n.global.t('settings.company.loadFailed'),
      )
      return false
    } finally {
      loading.value = false
    }
  }

  async function fetchPrintProfile(): Promise<boolean> {
    try {
      const { data } = await api.get<CompanyPrintProfile>(
        '/company/print-profile',
      )
      printProfile.value = data
      return true
    } catch {
      return false
    }
  }

  async function updateConfig(
    payload: CompanyPayload,
  ): Promise<CompanyConfig | null> {
    error.value = ''
    try {
      const { data } = await api.patch('/company', payload)
      config.value = data
      fiscalSettingsLoaded.value = false
      applyMoneyConfig({
        currencyCode: data.currencyCode,
        fractionDigits: data.moneyFractionDigits,
        roundingMode: data.roundingMode,
      })
      applyDateFormat({ dateFormat: data.dateFormat })
      return data
    } catch (e: any) {
      error.value = getErrorMessage(
        e,
        i18n.global.t('settings.company.saveFailed'),
      )
      return null
    }
  }

  const fiscalYearRequired = ref(false)
  const fiscalYearStartMonth = ref(1)
  const fiscalPeriodOptions = ref<FiscalPeriodOption[]>([])
  const fiscalSettingsLoaded = ref(false)
  const fiscalSettingsLoading = ref(false)

  async function fetchFiscalSettings(force = false): Promise<boolean> {
    if (fiscalSettingsLoaded.value && !force) return true
    fiscalSettingsLoading.value = true
    try {
      const { data } = await api.get<FiscalSettings>('/company/fiscal-settings')
      fiscalYearRequired.value = Boolean(data.fiscalYearRequired)
      fiscalYearStartMonth.value = Number(data.fiscalYearStartMonth) || 1
      fiscalPeriodOptions.value = data.items ?? []
      return true
    } catch {
      return false
    } finally {
      fiscalSettingsLoaded.value = true
      fiscalSettingsLoading.value = false
    }
  }

  const fiscalPeriods = ref<FiscalPeriod[]>([])
  const fiscalLoading = ref(false)
  const fiscalError = ref('')

  async function fetchFiscalPeriods(): Promise<boolean> {
    fiscalError.value = ''
    fiscalLoading.value = true
    try {
      const { data } = await api.get<{ items: FiscalPeriod[] }>(
        '/company/fiscal-periods',
      )
      fiscalPeriods.value = data.items
      return true
    } catch (e: any) {
      fiscalError.value = getErrorMessage(
        e,
        i18n.global.t('settings.fiscalPeriods.loadFailed'),
      )
      return false
    } finally {
      fiscalLoading.value = false
    }
  }

  async function createFiscalPeriod(
    payload: FiscalPeriodPayload,
  ): Promise<FiscalPeriod | null> {
    fiscalError.value = ''
    try {
      const { data } = await api.post<FiscalPeriod>(
        '/company/fiscal-periods',
        payload,
      )
      fiscalSettingsLoaded.value = false
      return data
    } catch (e: any) {
      fiscalError.value = getErrorMessage(
        e,
        i18n.global.t('settings.fiscalPeriods.saveFailed'),
      )
      return null
    }
  }

  async function updateFiscalPeriod(
    id: string,
    payload: FiscalPeriodPayload,
  ): Promise<FiscalPeriod | null> {
    fiscalError.value = ''
    try {
      const { data } = await api.patch<FiscalPeriod>(
        `/company/fiscal-periods/${id}`,
        payload,
      )
      fiscalSettingsLoaded.value = false
      return data
    } catch (e: any) {
      fiscalError.value = getErrorMessage(
        e,
        i18n.global.t('settings.fiscalPeriods.updateFailed'),
      )
      return null
    }
  }

  async function deleteFiscalPeriod(id: string): Promise<boolean | null> {
    fiscalError.value = ''
    try {
      await api.delete(`/company/fiscal-periods/${id}`)
      fiscalSettingsLoaded.value = false
      return true
    } catch (e: any) {
      fiscalError.value = getErrorMessage(
        e,
        i18n.global.t('settings.fiscalPeriods.deleteFailed'),
      )
      return null
    }
  }

  async function closeFiscalPeriod(
    id: string,
  ): Promise<FiscalPeriod | null> {
    fiscalError.value = ''
    try {
      const { data } = await api.post<FiscalPeriod>(
        `/company/fiscal-periods/${id}/close`,
      )
      fiscalSettingsLoaded.value = false
      return data
    } catch (e: any) {
      fiscalError.value = getErrorMessage(
        e,
        i18n.global.t('settings.fiscalPeriods.closeFailed'),
      )
      return null
    }
  }

  async function reopenFiscalPeriod(
    id: string,
  ): Promise<FiscalPeriod | null> {
    fiscalError.value = ''
    try {
      const { data } = await api.post<FiscalPeriod>(
        `/company/fiscal-periods/${id}/reopen`,
      )
      fiscalSettingsLoaded.value = false
      return data
    } catch (e: any) {
      fiscalError.value = getErrorMessage(
        e,
        i18n.global.t('settings.fiscalPeriods.reopenFailed'),
      )
      return null
    }
  }

  return {
    config,
    printProfile,
    loading,
    error,
    fetchConfig,
    fetchPrintProfile,
    updateConfig,
    fiscalYearRequired,
    fiscalYearStartMonth,
    fiscalPeriodOptions,
    fiscalSettingsLoaded,
    fiscalSettingsLoading,
    fetchFiscalSettings,
    fiscalPeriods,
    fiscalLoading,
    fiscalError,
    fetchFiscalPeriods,
    createFiscalPeriod,
    updateFiscalPeriod,
    deleteFiscalPeriod,
    closeFiscalPeriod,
    reopenFiscalPeriod,
  }
})
