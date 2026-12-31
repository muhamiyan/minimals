<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import {
  Button,
  Combobox,
  DatePicker,
  Dropdown,
  ErrorMessage,
  FormControl,
  FormLabel,
  ScrollArea,
  Select,
  Spinner,
  TextInput,
  Tooltip,
  dialog,
  toast,
} from 'frappe-ui'
import { List, ListCell, ListHeader, ListHeaderCell, ListRow, ListRows } from 'frappe-ui/list'

import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import ColumnResizeHandle from '@/shared/components/ColumnResizeHandle.vue'
import FieldLabel from '@/shared/components/FieldLabel.vue'
import FieldTooltip from '@/shared/components/FieldTooltip.vue'
import FormSection from '@/shared/components/FormSection.vue'
import StatusPill from '@/shared/components/StatusPill.vue'
import { ColumnWidths } from '@/shared/components/columnWidths'
import {
  CURRENCY_CODES,
  datePickerFormat,
  formatMoney,
  getBaseCurrencyCode,
} from '@/shared/format'
import { useCoaStore } from '@/features/coa/store'
import { useSettingsStore } from '@/features/settings/store'
import { useTemplatesStore, type Template } from '@/features/templates/store'

import VariableTable from '../components/VariableTable.vue'
import { useFiscalPeriodField } from '../useFiscalPeriod'


import { useTransactionsStore, type PreviewLine, type TransactionDetail } from '../store'

const { t } = useI18n()
const transactions = useTransactionsStore()
const templates = useTemplatesStore()
const settings = useSettingsStore()
const coa = useCoaStore()
const route = useRoute()
const router = useRouter()

const editingId = computed(() =>
  route.name === 'TransactionEdit' ? String(route.params.id) : null,
)
const isEdit = computed(() => editingId.value !== null)

interface VariableRow {
  name: string
  value: string
}

interface MappingRow {
  lineId: string
  accountId: string | null
}

const loading = ref(false)
const saving = ref(false)
const gateReady = ref(false)
const useFullWidth = ref(false)
const containerClass = computed(() =>
  useFullWidth.value
    ? 'mx-auto w-full px-3 sm:px-5'
    : 'mx-auto w-full max-w-[940px] px-3 sm:px-5',
)
const statusLabel = computed(
  () =>
    ({
      DRAFT: t('transactions.status.draft'),
      POSTED: t('transactions.status.posted'),
      VOID: t('transactions.status.void'),
    }) as Record<string, string>,
)
const statusTheme = computed(
  () =>
    ({
      DRAFT: 'gray',
      POSTED: 'green',
      VOID: 'red',
    }) as Record<string, string>,
)
const baseCurrency = getBaseCurrencyCode()
const currencyOptions = CURRENCY_CODES.map((code) => ({
  label: code,
  value: code,
}))
const form = ref({
  templateId: '',
  transactionDate: new Date().toISOString().slice(0, 10),
  fiscalPeriodId: '',
  amount: '',
  currencyCode: baseCurrency,
  exchangeRate: '1',
  description: '',
  referenceNumber: '',
  notes: '',
})
const {
  required: fiscalRequired,
  errorKey: fiscalErrorKey,
  errorMessage: fiscalErrorMessage,
  options: fiscalPeriodOptions,
  description: fiscalPeriodDescription,
  setPeriod: setFiscalPeriod,
} = useFiscalPeriodField(form)
const isForeign = computed(() => form.value.currencyCode !== baseCurrency)
const exchangeRateNumber = computed(() =>
  parseFloat(form.value.exchangeRate),
)
const template = ref<Template | null>(null)
const mappings = ref<MappingRow[]>([])
const variables = ref<VariableRow[]>([])
const previewLines = ref<PreviewLine[] | null>(null)
const previewLoading = ref(false)
const detail = ref<TransactionDetail | null>(null)

const isDetailedTemplate = computed(
  () => template.value?.templateType === 'DETAILED',
)
const usesAmount = computed(() =>
  (template.value?.lines ?? []).some((line) => /\bamount\b/.test(line.formula)),
)
const previewByLineOrder = computed(
  () => new Map((previewLines.value ?? []).map((line) => [line.lineOrder, line])),
)
const previewDebitTotal = computed(() =>
  (previewLines.value ?? [])
    .filter((line) => line.position === 'DEBIT')
    .reduce((sum, line) => sum + (parseFloat(line.amount) || 0), 0),
)
const previewCreditTotal = computed(() =>
  (previewLines.value ?? [])
    .filter((line) => line.position === 'CREDIT')
    .reduce((sum, line) => sum + (parseFloat(line.amount) || 0), 0),
)
const payloadAmount = computed(() => {
  if (usesAmount.value) return form.value.amount
  if (previewDebitTotal.value > 0) return String(previewDebitTotal.value)
  return detail.value?.amount || form.value.amount || '1'
})
const baseAmountDisplay = computed(() => {
  const amount = parseFloat(payloadAmount.value)
  const rate = isForeign.value ? exchangeRateNumber.value : 1
  if (!Number.isFinite(amount) || amount <= 0) return ''
  if (!Number.isFinite(rate) || rate <= 0) return ''
  return formatMoney(amount * rate)
})
const currentStatus = computed(() => detail.value?.status ?? 'DRAFT')
const initialSnapshot = ref('')
const currentSnapshot = computed(() =>
  JSON.stringify({
    form: form.value,
    mappings: mappings.value,
    variables: variables.value,
  }),
)
const isDirty = computed(
  () => isEdit.value && initialSnapshot.value !== currentSnapshot.value,
)

let previewTimer: ReturnType<typeof setTimeout> | null = null

onMounted(async () => {
  loading.value = true
  try {
    await settings.fetchFiscalSettings()
    coa.fetchAccounts()
    await templates.listAll()
    if (isEdit.value && editingId.value) {
      detail.value = await transactions.getTransaction(editingId.value)
      if (!detail.value) {
        await router.replace({ name: 'Transactions' })
        return
      }
      if (detail.value.templateId) {
        template.value = await templates.getTemplate(detail.value.templateId)
      }
      populateFromDetail(detail.value)
      if (template.value) {
        const existing = new Map(
          detail.value.mappings.map((mapping) => [
            mapping.templateLineId,
            mapping.accountId,
          ]),
        )
        mappings.value = template.value.lines
          .filter((line) => !line.accountId)
          .map((line) => ({
            lineId: line.id,
            accountId: existing.get(line.id) ?? null,
          }))
        schedulePreview()
      }
    } else {
      const templateId = route.query.templateId
      if (typeof templateId === 'string' && templateId) {
        form.value.templateId = templateId
        await selectTemplate(templateId)
      }
    }
    if (isEdit.value) initialSnapshot.value = currentSnapshot.value
  } finally {
    loading.value = false
    gateReady.value = true
  }
})

function populateFromDetail(data: TransactionDetail) {
  form.value = {
    templateId: data.templateId ?? '',
    transactionDate: data.transactionDate,
    fiscalPeriodId: data.fiscalPeriodId ?? '',
    amount: data.amount,
    currencyCode: data.currencyCode || baseCurrency,
    exchangeRate: data.exchangeRate || '1',
    description: data.description,
    referenceNumber: data.referenceNumber ?? '',
    notes: data.notes ?? '',
  }
  mappings.value = data.mappings.map((mapping) => ({
    lineId: mapping.templateLineId,
    accountId: mapping.accountId,
  }))
}

function templateVariables(lines: Template['lines']): VariableRow[] {
  const seen = new Set<string>()
  const rows: VariableRow[] = []
  for (const line of lines) {
    for (const match of line.formula.matchAll(/[A-Za-z_][A-Za-z0-9_]*/g)) {
      const name = match[0]
      if (name === 'amount' || seen.has(name)) continue
      seen.add(name)
      rows.push({ name, value: '' })
    }
  }
  return rows
}

async function selectTemplate(id: string) {
  template.value = await templates.getTemplate(id)
  mappings.value = (template.value?.lines ?? [])
    .filter((line) => !line.accountId)
    .map((line) => ({ lineId: line.id, accountId: null }))
  variables.value = templateVariables(template.value?.lines ?? [])
  schedulePreview()
}

const amountNumber = computed(() => parseFloat(form.value.amount))

const mappedAccounts = computed(() =>
  new Map(mappings.value.map((row) => [row.lineId, row.accountId])),
)

const variablesPayload = computed(() => {
  const payload: Record<string, string> = {}
  for (const row of variables.value) {
    const name = row.name.trim()
    if (name && row.value.trim() !== '') payload[name] = row.value
  }
  return payload
})

const variablesComplete = computed(() =>
  variables.value.every((row) => row.value.trim() !== ''),
)

const entryColumnWidths = new ColumnWidths('minimals:transaction-entry-columns')
const entryWidths = ref<Record<string, number>>({ ...entryColumnWidths.widths })

function setEntryWidth(
  key: string,
  width: number | undefined,
  persist = false,
) {
  entryColumnWidths.set(key, width, persist)
  entryWidths.value = { ...entryColumnWidths.widths }
}

const entryColumns = computed(() => [
  { id: 'position', minWidth: 6, track: '6rem' },
  { id: 'account', minWidth: 10, track: 'minmax(10rem,1.4fr)' },
  ...(isDetailedTemplate.value
    ? [{ id: 'formula', minWidth: 8, track: 'minmax(8rem,1fr)' }]
    : []),
  { id: 'debit', minWidth: 7.5, track: 'minmax(7.5rem,1fr)' },
  { id: 'credit', minWidth: 7.5, track: 'minmax(7.5rem,1fr)' },
])

const entryTracks = computed(() => [
  '2rem',
  ...entryColumns.value.map((column) =>
    entryWidths.value[column.id]
      ? `${entryWidths.value[column.id]}px`
      : column.track,
  ),
])

const entryMinWidth = computed(() => {
  let rem = 2
  let fixed = 0
  for (const column of entryColumns.value) {
    const width = entryWidths.value[column.id]
    if (width) fixed += width
    else rem += column.minWidth
  }
  const gaps = entryColumns.value.length * 0.5
  return `calc(${rem + gaps}rem + ${fixed}px)`
})

function sanitizeAmount(raw: string): string {
  let clean = raw.replace(/[^\d.]/g, '')
  const firstDot = clean.indexOf('.')
  if (firstDot !== -1) {
    clean =
      clean.slice(0, firstDot + 1) +
      clean.slice(firstDot + 1).replace(/\./g, '')
  }
  return clean
}

function onAmountInput(event: Event) {
  const input = event.target as HTMLInputElement
  const clean = sanitizeAmount(input.value)
  if (clean !== input.value) input.value = clean
  form.value.amount = clean
}

function blockNonNumericKey(event: KeyboardEvent) {
  if (event.ctrlKey || event.metaKey || event.altKey) return
  if (event.key.length === 1 && !/[0-9.]/.test(event.key)) {
    event.preventDefault()
  }
}

function selectOnFocus(event: FocusEvent) {
  ;(event.target as HTMLInputElement).select()
}

function lineAmountLabel(line: Template['lines'][number]): string {
  const amount = previewByLineOrder.value.get(line.lineOrder)?.amount
  return amount ? formatMoney(amount) : ''
}

const editVariables = computed(() => {
  const payload: Record<string, string> = {}
  for (const row of detail.value?.variables ?? []) {
    payload[row.variableName] = row.variableValue
  }
  return payload
})

function schedulePreview() {
  if (previewTimer) clearTimeout(previewTimer)
  previewTimer = setTimeout(runPreview, 300)
}

async function runPreview() {
  if (!form.value.templateId) {
    previewLines.value = null
    return
  }
  const amount = usesAmount.value ? form.value.amount : '1'
  if (!amount || Number.isNaN(parseFloat(amount)) || parseFloat(amount) <= 0) {
    previewLines.value = null
    return
  }
  previewLoading.value = true
  const lines = await transactions.preview(
    form.value.templateId,
    amount,
    editingId.value ? editVariables.value : variablesPayload.value,
    form.value.currencyCode,
    isForeign.value ? form.value.exchangeRate : '1',
  )
  previewLoading.value = false
  previewLines.value = lines
}

watch(
  () => [
    form.value.amount,
    form.value.templateId,
    form.value.currencyCode,
    form.value.exchangeRate,
  ],
  () => schedulePreview(),
)

watch(variables, () => schedulePreview(), { deep: true })

function accountLabel(accountId: string | null): string {
  if (!accountId) return ''
  const option = coa.accountOptions.find((o) => o.value === accountId)
  return option ? option.label : accountId
}

function lineAccountLabel(lineId: string, fixedAccountId: string | null): string {
  if (fixedAccountId) return accountLabel(fixedAccountId)
  return accountLabel(mappedAccounts.value.get(lineId) ?? null)
}

const needsMapping = (lineId: string, fixedAccountId: string | null) =>
  !fixedAccountId

const amountValid = computed(() => {
  if (usesAmount.value) {
    return !Number.isNaN(amountNumber.value) && amountNumber.value > 0
  }
  return previewLines.value !== null && previewDebitTotal.value > 0
})

const canSave = computed(
  () =>
    form.value.templateId !== '' &&
    form.value.transactionDate !== '' &&
    amountValid.value &&
    (!isForeign.value ||
      (Number.isFinite(exchangeRateNumber.value) &&
        exchangeRateNumber.value > 0)) &&
    form.value.description.trim() !== '' &&
    variablesComplete.value &&
    !fiscalErrorKey.value,
)

function onCurrencyChange(value: unknown) {
  const code = String(value || baseCurrency)
  form.value.currencyCode = code
  if (code === baseCurrency) {
    form.value.exchangeRate = '1'
  } else if (!form.value.exchangeRate || form.value.exchangeRate === '1') {
    form.value.exchangeRate = ''
  }
}

const canPost = computed(
  () =>
    canSave.value &&
    (template.value?.lines ?? []).every(
      (line) =>
        !!line.accountId ||
        !!mappedAccounts.value.get(line.id),
    ),
)

function mappingFor(lineId: string): MappingRow | undefined {
  return mappings.value.find((row) => row.lineId === lineId)
}

function requestSave(andPost: boolean) {
  if (saving.value || !canSave.value) return
  if (andPost && !canPost.value) {
    toast.warning(t('transactions.form.mappingRequired'))
    return
  }
  dialog.confirm({
    title: andPost
      ? t('shared.confirmPostTitle')
      : t('shared.confirmSaveTitle'),
    message: andPost
      ? t('shared.confirmPostMessage')
      : t('shared.confirmSaveMessage'),
    confirmLabel: andPost
      ? t('transactions.form.savePost')
      : editingId.value
        ? t('transactions.form.save')
        : t('transactions.form.saveDraft'),
    cancelLabel: t('shared.cancel'),
    onConfirm: async () => {
      await onSave(andPost)
    },
  })
}

async function onSave(andPost: boolean) {
  if (saving.value || !canSave.value) return
  if (andPost && !canPost.value) {
    toast.warning(t('transactions.form.mappingRequired'))
    return
  }
  saving.value = true
  const payload = {
    templateId: form.value.templateId,
    transactionDate: form.value.transactionDate,
    fiscalPeriodId: form.value.fiscalPeriodId || null,
    amount: payloadAmount.value,
    currencyCode: form.value.currencyCode,
    exchangeRate: isForeign.value ? form.value.exchangeRate.trim() : '1',
    description: form.value.description.trim(),
    referenceNumber: form.value.referenceNumber.trim() || null,
    notes: form.value.notes.trim() || null,
    accountMappings: mappings.value
      .filter((row) => row.accountId)
      .map((row) => ({
        templateLineId: row.lineId,
        accountId: row.accountId as string,
      })),
    ...(editingId.value ? {} : { variables: variablesPayload.value }),
  }
  const saved = editingId.value
    ? await transactions.updateTransaction(editingId.value, payload)
    : await transactions.createTransaction(payload)
  if (!saved) {
    saving.value = false
    toast.error(transactions.error || t('transactions.errors.saveTransaction'))
    return
  }
  if (andPost) {
    const posted = await transactions.postTransaction(saved.id)
    if (!posted) {
      saving.value = false
      toast.error(
        transactions.error || t('transactions.errors.postFailed'),
      )
      await router.push({ name: 'TransactionDetail', params: { id: saved.id } })
      return
    }
    toast.success(t('transactions.form.postedSuccess'))
  } else {
    toast.success(
      editingId.value ? t('transactions.form.updatedSuccess') : t('transactions.form.draftSavedSuccess'),
    )
  }
  saving.value = false
  await router.push({ name: 'TransactionDetail', params: { id: saved.id } })
}

function onCancel() {
  router.push({ name: 'Transactions' })
}

function toggleWidth() {
  useFullWidth.value = !useFullWidth.value
}

function openPrintView() {
  if (!editingId.value) return
  router.push({ name: 'TransactionPrint', params: { id: editingId.value } })
}

const actionOptions = computed(() => [
  {
    label: useFullWidth.value
      ? t('shared.formWidth')
      : t('shared.fullWidth'),
    icon: useFullWidth.value ? 'lucide-minimize-2' : 'lucide-maximize-2',
    onClick: toggleWidth,
  },
  ...(!isEdit.value
    ? [
        {
          label: t('transactions.form.savePost'),
          icon: 'lucide-send',
          onClick: () => requestSave(true),
        },
      ]
    : []),
  { label: t('shared.cancel'), icon: 'lucide-x', onClick: onCancel },
])
</script>

<template>
  <AppPageHeader
    :title="isEdit ? t('transactions.form.editTitle') : t('transactions.form.createTitle')"
    :parent="{ label: t('nav.transactions'), route: { name: 'Transactions' } }"
  >
    <template #leading>
      <StatusPill
        :status="statusLabel[currentStatus] ?? currentStatus"
        :theme="statusTheme[currentStatus] ?? 'gray'"
      />
    </template>
    <template #actions>
      <Button
        v-if="isEdit && !isDirty"
        variant="subtle"
        theme="gray"
        icon="lucide-printer"
        :label="t('print.open')"
        :tooltip="t('print.open')"
        @click="openPrintView"
      />
      <Dropdown :options="actionOptions" align="end">
        <template #trigger>
          <Button
            variant="subtle"
            theme="gray"
            icon="lucide-ellipsis"
            :label="t('shared.actions')"
            :tooltip="t('tooltip.actions')"
          />
        </template>
      </Dropdown>
      <Button
        variant="solid"
        theme="gray"
        :label="isEdit ? t('transactions.form.save') : t('transactions.form.saveDraft')"
        :loading="saving"
        :disabled="!canSave"
        @click="requestSave(false)"
      />
    </template>
    <template #suffix>
      <Button
        v-if="isEdit && !isDirty"
        variant="ghost"
        theme="gray"
        icon="lucide-printer"
        :label="t('print.open')"
        :tooltip="t('print.open')"
        @click="openPrintView"
      />
      <Dropdown :options="actionOptions" align="end">
        <template #trigger>
          <Button
            variant="ghost"
            theme="gray"
            icon="lucide-ellipsis"
            :label="t('shared.actions')"
            :tooltip="t('tooltip.actions')"
          />
        </template>
      </Dropdown>
      <Button
        variant="ghost"
        icon="lucide-check"
        :label="isEdit ? t('transactions.form.save') : t('transactions.form.saveDraft')"
        :tooltip="isEdit ? t('transactions.form.save') : t('transactions.form.saveDraft')"
        :loading="saving"
        :disabled="!canSave"
        @click="requestSave(false)"
      />
    </template>
  </AppPageHeader>

  <div v-if="!gateReady" class="flex justify-center py-10">
    <Spinner />
  </div>
  <div v-else :class="containerClass">
    <StatusPill
      class="mb-3 mt-4 sm:hidden"
      :status="statusLabel[currentStatus] ?? currentStatus"
      :theme="statusTheme[currentStatus] ?? 'gray'"
    />
    <ErrorMessage v-if="transactions.error" :message="transactions.error" class="mt-4" />

    <div class="divide-y divide-outline-gray-1">
      <FormSection>
        <FieldTooltip :text="t('transactions.form.templateDescription')">
          <Combobox size="md"
            v-model="form.templateId"
            :placeholder="t('transactions.form.selectTemplate')"
            :options="templates.items.map((item) => ({ label: item.name, value: item.id }))"
            :disabled="isEdit"
            @update:model-value="(value: any) =>
              selectTemplate(String(value ?? ''))
            "
            required
          >
            <template #label="{ required }">
              <FieldLabel
                :label="t('transactions.form.template')"
                :required="required"
              />
            </template>
          </Combobox>
        </FieldTooltip>
        <FieldTooltip :text="t('transactions.form.dateDescription')">
          <div class="space-y-1.5">
            <FormLabel :label="t('transactions.form.date')" required />
            <DatePicker size="md"
              v-model="form.transactionDate"
              :format="datePickerFormat"
              required
            />
          </div>
        </FieldTooltip>
        <FieldTooltip :text="fiscalPeriodDescription">
          <Select size="md"
            :model-value="form.fiscalPeriodId"
            :placeholder="t('transactions.form.selectFiscalYear')"
            :options="fiscalPeriodOptions"
            :disabled="fiscalRequired"
            :required="fiscalRequired"
            :error="fiscalErrorMessage"
            @update:model-value="setFiscalPeriod"
          >
            <template #label="{ required }">
              <FieldLabel
                :label="t('transactions.form.fiscalYear')"
                :required="required"
              />
            </template>
          </Select>
        </FieldTooltip>
        <FieldTooltip
          :text="
            t('transactions.form.currencyDescription', { base: baseCurrency })
          "
        >
          <Select size="md"
            :model-value="form.currencyCode"
            :options="currencyOptions"
            @update:model-value="onCurrencyChange"
          >
            <template #label="{ required }">
              <FieldLabel
                :label="t('transactions.form.currency')"
                :required="required"
              />
            </template>
          </Select>
        </FieldTooltip>
        <FieldTooltip
          v-if="isForeign"
          :text="
            t('transactions.form.exchangeRateDescription', {
              currency: form.currencyCode,
              base: baseCurrency,
            })
          "
        >
          <FormControl size="md" v-model="form.exchangeRate" type="number" required>
            <template #label="{ required }">
              <FieldLabel
                :label="t('transactions.form.exchangeRate')"
                :required="required"
              />
            </template>
          </FormControl>
        </FieldTooltip>
        <FieldTooltip
          v-if="isForeign && baseAmountDisplay"
          :text="t('transactions.form.baseAmountHint', { base: baseCurrency })"
        >
          <FormControl size="md" :model-value="baseAmountDisplay" disabled>
            <template #label="{ required }">
              <FieldLabel
                :label="t('transactions.form.baseAmount')"
                :required="required"
              />
            </template>
          </FormControl>
        </FieldTooltip>
        <FieldTooltip :text="t('transactions.form.descriptionDescription')">
          <FormControl size="md"
            v-model="form.description"
            placeholder="Pembelian persediaan"
            required
          >
            <template #label="{ required }">
              <FieldLabel
                :label="t('transactions.form.description')"
                :required="required"
              />
            </template>
          </FormControl>
        </FieldTooltip>
        <FieldTooltip :text="t('transactions.form.referenceDescription')">
          <FormControl size="md"
            v-model="form.referenceNumber"
            :placeholder="t('transactions.form.optional')"
          >
            <template #label="{ required }">
              <FieldLabel
                :label="t('transactions.form.referenceNumber')"
                :required="required"
              />
            </template>
          </FormControl>
        </FieldTooltip>
        <FieldTooltip :text="t('transactions.form.notesDescription')">
          <FormControl size="md"
            v-model="form.notes"
            :placeholder="t('transactions.form.optional')"
          >
            <template #label="{ required }">
              <FieldLabel
                :label="t('transactions.form.notes')"
                :required="required"
              />
            </template>
          </FormControl>
        </FieldTooltip>
      </FormSection>

      <template v-if="template">
        <FormSection
          :title="t('transactions.manual.lines')"
          :title-tooltip="t('templates.editor.linesDescription')"
        >
          <div class="flex min-w-0 flex-col md:col-span-2 w-full">
            <FormLabel
              class="mb-1"
              :label="t('templates.editor.linesLabel')"
              required
            />
            <div class="max-w-full overflow-hidden rounded-6 border border-outline-gray-1">
              <ScrollArea
                orientation="both"
                class="w-full"
                viewport-class="pb-2"
              >
                <div class="min-w-fit">
              <List
                :row-height="48"
                :columns="{ base: entryTracks }"
                divider="full"
                class="list-gap-2 list-row-px-0 text-base"
                :style="{ minWidth: entryMinWidth }"
              >
                <ListHeader class="!h-auto min-h-8 py-1">
                  <ListHeaderCell class="justify-center">#</ListHeaderCell>
                  <ListHeaderCell
                    class="group relative min-w-0 items-center self-stretch px-3 [&>span]:min-w-0"
                  >
                    <Tooltip :text="t('transactions.manual.positionDescription')">
                      <span class="block min-w-0 truncate">{{ t('transactions.manual.position') }}</span>
                    </Tooltip>
                    <template #suffix>
                      <ColumnResizeHandle
                        :label="t('transactions.manual.position')"
                        :width="entryWidths.position"
                        keep-label
                        @resize="(width) => setEntryWidth('position', width)"
                        @commit="(width) => setEntryWidth('position', width, true)"
                        @fit="setEntryWidth('position', undefined, true)"
                      />
                    </template>
                  </ListHeaderCell>
                  <ListHeaderCell
                    class="group relative min-w-0 items-center self-stretch px-3 [&>span]:min-w-0"
                  >
                    <Tooltip :text="t('transactions.form.accountDescription')">
                      <span class="block min-w-0 truncate">{{ t('transactions.form.account') }}</span>
                    </Tooltip>
                    <template #suffix>
                      <ColumnResizeHandle
                        :label="t('transactions.form.account')"
                        :width="entryWidths.account"
                        keep-label
                        @resize="(width) => setEntryWidth('account', width)"
                        @commit="(width) => setEntryWidth('account', width, true)"
                        @fit="setEntryWidth('account', undefined, true)"
                      />
                    </template>
                  </ListHeaderCell>
                  <ListHeaderCell
                    v-if="isDetailedTemplate"
                    class="group relative min-w-0 items-center self-stretch px-3 [&>span]:min-w-0"
                  >
                    <Tooltip :text="t('templates.editor.formulaDescription')">
                      <span class="block min-w-0 truncate">{{ t('templates.editor.formula') }}</span>
                    </Tooltip>
                    <template #suffix>
                      <ColumnResizeHandle
                        :label="t('templates.editor.formula')"
                        :width="entryWidths.formula"
                        keep-label
                        @resize="(width) => setEntryWidth('formula', width)"
                        @commit="(width) => setEntryWidth('formula', width, true)"
                        @fit="setEntryWidth('formula', undefined, true)"
                      />
                    </template>
                  </ListHeaderCell>
                  <ListHeaderCell
                    class="group relative min-w-0 items-center self-stretch justify-end text-end px-3 [&>span]:min-w-0"
                  >
                    <Tooltip :text="t('transactions.manual.lineAmountDescription')">
                      <span class="block min-w-0 truncate">{{ t('transactions.manual.debit') }}</span>
                    </Tooltip>
                    <template #suffix>
                      <ColumnResizeHandle
                        :label="t('transactions.manual.debit')"
                        :width="entryWidths.debit"
                        keep-label
                        @resize="(width) => setEntryWidth('debit', width)"
                        @commit="(width) => setEntryWidth('debit', width, true)"
                        @fit="setEntryWidth('debit', undefined, true)"
                      />
                    </template>
                  </ListHeaderCell>
                  <ListHeaderCell
                    class="group relative min-w-0 items-center self-stretch justify-end text-end px-3 [&>span]:min-w-0"
                  >
                    <Tooltip :text="t('transactions.manual.lineAmountDescription')">
                      <span class="block min-w-0 truncate">{{ t('transactions.manual.credit') }}</span>
                    </Tooltip>
                    <template #suffix>
                      <ColumnResizeHandle
                        :label="t('transactions.manual.credit')"
                        :width="entryWidths.credit"
                        keep-label
                        @resize="(width) => setEntryWidth('credit', width)"
                        @commit="(width) => setEntryWidth('credit', width, true)"
                        @fit="setEntryWidth('credit', undefined, true)"
                      />
                    </template>
                  </ListHeaderCell>
                </ListHeader>
                <ListRows :items="template.lines" v-slot="{ item: line, index }">
                  <ListRow :value="line.id" class="min-h-12 w-full">
                    <ListCell class="justify-center tabular-nums text-ink-gray-4">
                      {{ index + 1 }}
                    </ListCell>
                    <ListCell class="min-w-0 px-1">
                      <div
                        class="flex h-8 w-full min-w-0 items-center rounded-4 border border-transparent bg-surface-gray-1 px-2.5 text-base leading-tighter text-ink-gray-5 transition-colors hover:bg-surface-gray-2"
                      >
                        <span class="truncate">
                          {{ line.position === 'DEBIT' ? t('transactions.manual.debit') : t('transactions.manual.credit') }}
                        </span>
                      </div>
                    </ListCell>
                    <ListCell class="min-w-0 px-1">
                      <FieldTooltip
                        v-if="needsMapping(line.id, line.accountId)"
                        :text="t('transactions.form.accountDescription')"
                        wrapper-class="w-full"
                      >
                        <Combobox
                          :model-value="mappingFor(line.id)?.accountId ?? null"
                          :placeholder="t('transactions.form.selectAccount')"
                          :options="coa.accountOptions"
                          required
                          class="w-full min-w-0"
                          variant="ghost"
                          size="md"
                          :aria-label="t('transactions.form.account')"
                          @update:model-value="
                            (value: any) => {
                              const row = mappingFor(line.id)
                              if (row) row.accountId = value == null ? null : String(value)
                            }
                          "
                        />
                      </FieldTooltip>
                      <div
                        v-else
                        class="flex h-8 w-full min-w-0 items-center rounded-4 border border-transparent bg-surface-gray-1 px-2.5 text-base leading-tighter text-ink-gray-5 transition-colors hover:bg-surface-gray-2"
                      >
                        <span class="truncate">{{ lineAccountLabel(line.id, line.accountId) }}</span>
                      </div>
                    </ListCell>
                    <ListCell v-if="isDetailedTemplate" class="min-w-0 px-1">
                      <div
                        class="flex h-8 w-full min-w-0 items-center rounded-4 border border-transparent bg-surface-gray-1 px-2.5 text-base leading-tighter text-ink-gray-5 transition-colors hover:bg-surface-gray-2"
                      >
                        <code class="truncate">{{ line.formula }}</code>
                      </div>
                    </ListCell>
                    <ListCell class="min-w-0 px-1">
                      <template v-if="line.position === 'DEBIT'">
                        <TextInput
                          v-if="line.formula.trim() === 'amount'"
                          :model-value="form.amount"
                          type="text"
                          inputmode="decimal"
                          :placeholder="t('transactions.manual.debit')"
                          required
                          class="w-full [&_input]:text-end [&_input]:tabular-nums"
                          variant="ghost"
                          size="md"
                          :aria-label="t('transactions.manual.debit')"
                          @keydown="blockNonNumericKey"
                          @input="onAmountInput"
                          @focus="selectOnFocus"
                        />
                        <div
                          v-else
                          class="flex h-8 w-full min-w-0 items-center justify-end rounded-4 border border-transparent bg-surface-gray-1 px-2.5 text-base leading-tighter text-ink-gray-5 tabular-nums"
                        >
                          {{ lineAmountLabel(line) }}
                        </div>
                      </template>
                    </ListCell>
                    <ListCell class="min-w-0 px-1">
                      <template v-if="line.position === 'CREDIT'">
                        <TextInput
                          v-if="line.formula.trim() === 'amount'"
                          :model-value="form.amount"
                          type="text"
                          inputmode="decimal"
                          :placeholder="t('transactions.manual.credit')"
                          required
                          class="w-full [&_input]:text-end [&_input]:tabular-nums"
                          variant="ghost"
                          size="md"
                          :aria-label="t('transactions.manual.credit')"
                          @keydown="blockNonNumericKey"
                          @input="onAmountInput"
                          @focus="selectOnFocus"
                        />
                        <div
                          v-else
                          class="flex h-8 w-full min-w-0 items-center justify-end rounded-4 border border-transparent bg-surface-gray-1 px-2.5 text-base leading-tighter text-ink-gray-5 tabular-nums"
                        >
                          {{ lineAmountLabel(line) }}
                        </div>
                      </template>
                    </ListCell>
                  </ListRow>
                </ListRows>
              </List>
                <div
                  class="grid items-center border-t border-outline-gray-1 bg-surface-gray-1 px-0 py-1 text-base text-ink-gray-7"
                  :style="{ gridTemplateColumns: entryTracks.join(' '), gap: 'var(--list-gap, 0.5rem)' }"
                >
                  <span />
                  <span />
                  <span />
                  <span v-if="isDetailedTemplate" />
                  <span class="justify-self-end pe-3">
                    <div class="flex flex-col items-end gap-0.5">
                      <span class="text-p-xs text-ink-gray-5">{{ t('transactions.list.totalDebit') }}</span>
                      <span class="text-p-sm-medium text-ink-gray-8 tabular-nums">{{ formatMoney(previewDebitTotal) }}</span>
                    </div>
                  </span>
                  <span class="justify-self-end pe-3">
                    <div class="flex flex-col items-end gap-0.5">
                      <span class="text-p-xs text-ink-gray-5">{{ t('transactions.list.totalCredit') }}</span>
                      <span class="text-p-sm-medium text-ink-gray-8 tabular-nums">{{ formatMoney(previewCreditTotal) }}</span>
                    </div>
                  </span>
                </div>
                </div>
              </ScrollArea>
            </div>
          </div>
        </FormSection>
      </template>

      <FormSection
        v-if="!isEdit && variables.length > 0"
        :title="t('transactions.form.variables')"
        :title-tooltip="t('transactions.form.variablesHint')"
      >
        <div class="space-y-2 md:col-span-2">
          <p class="block text-sm leading-tighter text-ink-gray-6">
            {{ t('transactions.form.variablesHint') }}
          </p>
          <VariableTable :rows="variables" />
        </div>
      </FormSection>
    </div>
  </div>
</template>

