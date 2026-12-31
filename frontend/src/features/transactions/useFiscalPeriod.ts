import { computed, watch, type Ref } from 'vue'
import { useI18n } from 'vue-i18n'

import { useSettingsStore } from '@/features/settings/store'
import {
  findFiscalPeriodCovering,
  fiscalPeriodCovers,
} from '@/shared/fiscal'

export interface FiscalPeriodForm {
  transactionDate: string
  fiscalPeriodId: string
}

export function useFiscalPeriodField(form: Ref<FiscalPeriodForm>) {
  const settings = useSettingsStore()
  const { t } = useI18n()

  const required = computed(() => settings.fiscalYearRequired)
  const loaded = computed(() => settings.fiscalSettingsLoaded)
  const periods = computed(() => settings.fiscalPeriodOptions)

  function syncForDate() {
    if (!required.value) return
    const covering = findFiscalPeriodCovering(
      form.value.transactionDate,
      periods.value,
    )
    form.value.fiscalPeriodId =
      covering && covering.status === 'OPEN' ? covering.id : ''
  }

  watch(
    () => [
      form.value.transactionDate,
      required.value,
      loaded.value,
      periods.value,
    ],
    () => {
      if (loaded.value && required.value) syncForDate()
    },
    { flush: 'sync' },
  )

  const errorKey = computed<string | null>(() => {
    if (!loaded.value || !form.value.transactionDate) return null
    const date = form.value.transactionDate
    const covering = findFiscalPeriodCovering(date, periods.value)
    if (required.value) {
      if (!covering) return 'fiscal_period_required'
      if (covering.status !== 'OPEN') return 'fiscal_period_closed'
      if (!form.value.fiscalPeriodId) return 'fiscal_period_required'
      return null
    }
    if (!form.value.fiscalPeriodId) return null
    const selected = periods.value.find(
      (period) => period.id === form.value.fiscalPeriodId,
    )
    if (!selected) return 'fiscal_period_not_found'
    if (selected.status !== 'OPEN') return 'fiscal_period_closed'
    if (!fiscalPeriodCovers(selected, date)) {
      return 'fiscal_period_date_mismatch'
    }
    return null
  })

  const errorMessage = computed(() =>
    errorKey.value ? t(`error.${errorKey.value}`) : '',
  )

  const options = computed(() => {
    const items: { label: string; value: string }[] = periods.value
      .filter((period) => period.status === 'OPEN')
      .map((period) => ({ label: period.name, value: period.id }))
    if (!required.value) {
      const selected = periods.value.find(
        (period) => period.id === form.value.fiscalPeriodId,
      )
      if (
        selected &&
        selected.status !== 'OPEN' &&
        !items.some((item) => item.value === selected.id)
      ) {
        items.push({
          label: `${selected.name} (${t('settings.fiscalPeriods.closedBadge')})`,
          value: selected.id,
        })
      }
      items.unshift({
        label: t('transactions.form.noFiscalPeriod'),
        value: '',
      })
    }
    return items
  })

  const description = computed(() =>
    required.value
      ? t('transactions.form.fiscalYearRequiredHint')
      : t('transactions.form.fiscalYearOptionalHint'),
  )

  function setPeriod(value: unknown) {
    if (required.value) return
    form.value.fiscalPeriodId = value ? String(value) : ''
  }

  return {
    required,
    loaded,
    errorKey,
    errorMessage,
    options,
    description,
    syncForDate,
    setPeriod,
  }
}
