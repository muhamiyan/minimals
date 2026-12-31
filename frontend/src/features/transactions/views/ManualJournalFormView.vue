<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import {
  Button,
  DatePicker,
  Dropdown,
  ErrorMessage,
  FormControl,
  FormLabel,
  Select,
  Spinner,
  dialog,
  toast,
} from 'frappe-ui'

import EditableGrid from '@/shared/components/EditableGrid.vue'
import FieldLabel from '@/shared/components/FieldLabel.vue'
import FieldTooltip from '@/shared/components/FieldTooltip.vue'
import FormSection from '@/shared/components/FormSection.vue'
import StatusPill from '@/shared/components/StatusPill.vue'
import type { GridColumn } from '@/shared/components/editableGrid'
import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import { useCoaStore } from '@/features/coa/store'
import { useSettingsStore } from '@/features/settings/store'
import {
  CURRENCY_CODES,
  datePickerFormat,
  getBaseCurrencyCode,
} from '@/shared/format'

import { useFiscalPeriodField } from '../useFiscalPeriod'
import { useJournalsStore, type TransactionDetail } from '../store'

const { t } = useI18n()
const journals = useJournalsStore()
const settings = useSettingsStore()
const coa = useCoaStore()
const route = useRoute()
const router = useRouter()

const editingId = computed(() =>
  route.name === 'ManualJournalEdit' ? String(route.params.id) : null,
)
const isEdit = computed(() => editingId.value !== null)

interface LineRow {
  accountId: string | null
  debit: string
  credit: string
}

const saving = ref(false)
const gateReady = ref(false)
const status = ref('DRAFT')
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
  transactionDate: new Date().toISOString().slice(0, 10),
  fiscalPeriodId: '',
  description: '',
  currencyCode: baseCurrency,
  exchangeRate: '1',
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
const lines = ref<LineRow[]>([newLine(), newLine()])
const initialSnapshot = ref('')
const currentSnapshot = computed(() =>
  JSON.stringify({ form: form.value, lines: lines.value }),
)
const isDirty = computed(
  () => isEdit.value && initialSnapshot.value !== currentSnapshot.value,
)

function newLine(): LineRow {
  return { accountId: null, debit: '', credit: '' }
}

/** Amounts this grid filled in automatically, so a re-edit can refresh them. */
const autoFilled = ref<Record<string, string>>({})

function parsedAmount(value: string): number {
  const n = parseFloat(value)
  return Number.isNaN(n) ? 0 : n
}

/** Mirrors the amount into the next row's opposite column while it's untouched. */
function autoFillNext(rowIndex: number, column: 'debit' | 'credit', amount: string) {
  const next = lines.value[rowIndex + 1]
  if (!next) return
  const opposite = column === 'debit' ? 'credit' : 'debit'
  const key = `${rowIndex + 1}:${column}`
  const oppositeKey = `${rowIndex + 1}:${opposite}`
  const oppositeValue = String(next[opposite] ?? '').trim()
  // Never overwrite what the user typed; values this grid filled may be replaced.
  if (parsedAmount(oppositeValue) > 0 && oppositeValue !== autoFilled.value[oppositeKey]) return
  const current = String(next[column] ?? '').trim()
  if (current !== '' && current !== autoFilled.value[key]) return
  if (oppositeValue !== '' && oppositeValue === autoFilled.value[oppositeKey]) {
    next[opposite] = ''
    delete autoFilled.value[oppositeKey]
  }
  next[column] = amount
  autoFilled.value[key] = amount
}

function onCellCommit({ rowIndex, columnId }: { rowIndex: number; columnId: string }) {
  const line = lines.value[rowIndex]
  if (!line) return
  if (columnId === 'debit' && parsedAmount(line.debit) > 0) {
    line.credit = '0'
    autoFillNext(rowIndex, 'credit', line.debit)
    lines.value = [...lines.value]
  } else if (columnId === 'credit' && parsedAmount(line.credit) > 0) {
    line.debit = '0'
    autoFillNext(rowIndex, 'debit', line.credit)
    lines.value = [...lines.value]
  }
}

const gridColumns = computed<GridColumn[]>(() => [
  {
    id: 'accountId',
    label: t('transactions.form.account'),
    type: 'account',
    options: coa.accountOptions,
    align: 'left',
    width: 200,
    required: true,
  },
  {
    id: 'debit',
    label: t('transactions.manual.debit'),
    type: 'number',
    align: 'right',
    width: 100,
    required: true,
  },
  {
    id: 'credit',
    label: t('transactions.manual.credit'),
    type: 'number',
    align: 'right',
    width: 100,
    required: true,
  },
  {
    id: '_action',
    label: '',
    type: 'action',
    width: 44,
  },
])

onMounted(async () => {
  try {
    await settings.fetchFiscalSettings()
    await coa.fetchAccounts()
    if (isEdit.value && editingId.value) {
      const detail = await journals.getManualJournal(editingId.value)
      if (!detail) {
        await router.replace({ name: 'Journals' })
        return
      }
      status.value = detail.status ?? 'DRAFT'
      form.value = {
        transactionDate: detail.transactionDate,
        fiscalPeriodId: detail.fiscalPeriodId ?? '',
        description: detail.description,
        currencyCode: detail.currencyCode || baseCurrency,
        exchangeRate: detail.exchangeRate || '1',
        referenceNumber: detail.referenceNumber ?? '',
        notes: detail.notes ?? '',
      }
      lines.value = detail.entries.map((entry) => ({
        accountId: entry.accountId,
        debit: entry.debitAmount !== '0' ? entry.debitAmount : '',
        credit: entry.creditAmount !== '0' ? entry.creditAmount : '',
      }))
      autoFilled.value = {}
      initialSnapshot.value = currentSnapshot.value
    }
  } finally {
    gateReady.value = true
  }
})

const parsed = (value: string) => {
  const n = parseFloat(value)
  return Number.isNaN(n) ? 0 : n
}

const debitTotal = computed(() =>
  lines.value.reduce((sum, line) => sum + parsed(line.debit), 0),
)

const creditTotal = computed(() =>
  lines.value.reduce((sum, line) => sum + parsed(line.credit), 0),
)

const balanced = computed(
  () =>
    debitTotal.value > 0 &&
    Math.round(debitTotal.value * 100) ===
      Math.round(creditTotal.value * 100),
)

const canSave = computed(
  () =>
    form.value.transactionDate !== '' &&
    form.value.description.trim() !== '' &&
    (!isForeign.value ||
      (Number.isFinite(exchangeRateNumber.value) &&
        exchangeRateNumber.value > 0)) &&
    lines.value.length >= 2 &&
    lines.value.every(
      (line) =>
        line.accountId !== null &&
        (parsed(line.debit) > 0 || parsed(line.credit) > 0),
    ) &&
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

function addLine() {
  lines.value.push({ accountId: null, debit: '', credit: '' })
}

function removeLine(index: number) {
  if (lines.value.length <= 2) return
  lines.value.splice(index, 1)
  autoFilled.value = {}
}

function payload() {
  return {
    transactionDate: form.value.transactionDate,
    fiscalPeriodId: form.value.fiscalPeriodId || null,
    description: form.value.description.trim(),
    currencyCode: form.value.currencyCode,
    exchangeRate: isForeign.value ? form.value.exchangeRate.trim() : '1',
    referenceNumber: form.value.referenceNumber.trim() || null,
    notes: form.value.notes.trim() || null,
    lines: lines.value.map((line) => {
      const isDebit = parsed(line.debit) > 0
      return {
        accountId: line.accountId as string,
        position: isDebit ? 'DEBIT' : 'CREDIT',
        amount: isDebit ? line.debit : line.credit,
      }
    }),
  }
}

function requestSave(andPost: boolean) {
  if (saving.value || !canSave.value) return
  if (!balanced.value) {
    toast.error(
      `${t('transactions.manual.notBalanced')}: ${t('transactions.manual.balanceHint')}`,
    )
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
      ? t('transactions.manual.savePost')
      : t('transactions.manual.saveDraft'),
    cancelLabel: t('shared.cancel'),
    onConfirm: async () => {
      await onSave(andPost)
    },
  })
}

async function onSave(andPost: boolean) {
  if (saving.value || !canSave.value) return
  saving.value = true
  const saved: TransactionDetail | null = editingId.value
    ? await journals.updateManualJournal(editingId.value, payload())
    : await journals.createManualJournal(payload())
  if (!saved) {
    saving.value = false
    toast.error(journals.error || t('transactions.errors.saveManualJournal'))
    return
  }
  if (andPost) {
    const posted = await journals.postManualJournal(saved.id)
    if (!posted) {
      saving.value = false
      toast.error(journals.error || t('transactions.errors.postFailed'))
      await router.push({ name: 'TransactionDetail', params: { id: saved.id } })
      return
    }
    toast.success(t('transactions.manual.postedSuccess'))
  } else {
    toast.success(t('transactions.manual.savedSuccess'))
  }
  saving.value = false
  await router.push({ name: 'TransactionDetail', params: { id: saved.id } })
}

function onCancel() {
  router.push({ name: 'Journals' })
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
          label: t('transactions.manual.savePost'),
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
    :title="
      isEdit
        ? t('transactions.manual.editTitle')
        : t('transactions.manual.createTitle')
    "
    :parent="{ label: t('nav.journals'), route: { name: 'Journals' } }"
  >
    <template #leading>
      <StatusPill
        :status="statusLabel[status] ?? status"
        :theme="statusTheme[status] ?? 'gray'"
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
        :label="t('transactions.manual.saveDraft')"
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
        :label="t('transactions.manual.saveDraft')"
        :tooltip="t('transactions.manual.saveDraft')"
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
      :status="statusLabel[status] ?? status"
      :theme="statusTheme[status] ?? 'gray'"
    />
    <ErrorMessage v-if="journals.error" :message="journals.error" class="mt-4" />

    <div class="divide-y divide-outline-gray-1">
      <FormSection>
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
        <FieldTooltip :text="t('transactions.form.descriptionDescription')">
          <FormControl size="md"
            v-model="form.description"
            :placeholder="t('transactions.manual.descriptionPlaceholder')"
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
        <FieldTooltip :text="t('transactions.form.referenceDescriptionShort')">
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

      <FormSection
        :title="t('transactions.manual.lines')"
        :title-tooltip="
          isForeign
            ? t('transactions.form.linesCurrencyHint', {
                currency: form.currencyCode,
                base: baseCurrency,
              })
            : t('transactions.manual.balanceHint')
        "
      >
        <EditableGrid
          class="md:col-span-2 w-full"
          :label="t('templates.editor.linesLabel')"
          required
          :columns="gridColumns"
          :rows="lines"
          :min-rows="2"
          :add-label="t('transactions.manual.addLine')"
          :remove-label="t('transactions.manual.removeLine')"
          :show-total-row="true"
          @add-row="addLine"
          @remove-row="removeLine"
          @cell-commit="onCellCommit"
        />
      </FormSection>
    </div>
  </div>
</template>
