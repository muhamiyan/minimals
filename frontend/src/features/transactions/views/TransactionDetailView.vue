<script setup lang="ts">
import ListHead from '@/shared/components/ListHead.vue'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useMediaQuery } from '@/shared/composables/useMediaQuery'
import { useRoute, useRouter } from 'vue-router'
import {
  Badge,
  Button,
  Dialog,
  Dropdown,
  DatePicker,
  ErrorMessage,
  FormControl,
  FormLabel,
  ScrollArea,
  Select,
  Skeleton,
  Spinner,
  Textarea,
  Tooltip,
  dialog,
  toast,
} from 'frappe-ui'
import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import FieldLabel from '@/shared/components/FieldLabel.vue'
import FieldTooltip from '@/shared/components/FieldTooltip.vue'
import FormSection from '@/shared/components/FormSection.vue'
import StatusPill from '@/shared/components/StatusPill.vue'
import LinkedEntriesPanel from '../components/LinkedEntriesPanel.vue'
import {
  List,
  ListCell,
  ListHeaderCell,
  ListRow,
  ListRows,
} from 'frappe-ui/list'

import { useAuthStore } from '@/features/auth/store'
import { useSettingsStore } from '@/features/settings/store'
import { usePageTitle } from '@/shared/pageTitle'
import {
  datePickerFormat,
  formatMoney,
  formatMoneyInCurrency,
  getBaseCurrencyCode,
} from '@/shared/format'

import { useJournalsStore, useTransactionsStore, type TransactionDetail } from '../store'

const { t } = useI18n()
const isDesktop = useMediaQuery('(min-width: 640px)')
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const store = useTransactionsStore()
const journals = useJournalsStore()
const settings = useSettingsStore()

const baseCurrency = getBaseCurrencyCode()
const loading = ref(true)
const gateReady = ref(false)
const detail = ref<TransactionDetail | null>(null)
const fiscalPeriodName = computed(() => {
  const id = detail.value?.fiscalPeriodId
  if (!id) return ''
  return (
    settings.fiscalPeriodOptions.find((period) => period.id === id)?.name ??
    id
  )
})

usePageTitle(
  () => {
    if (!detail.value) return null
    return (
      detail.value.transactionNumber ||
      detail.value.description ||
      t('transactions.detail.fallbackTitle')
    )
  },
  () => {
    const d = detail.value
    if (!d) return null
    const id = d.transactionNumber || d.description
    return id ? t('transactions.detail.description', { id }) : t('transactions.detail.descriptionEmpty')
  },
)

const voidOpen = ref(false)
const voidForm = ref({ reason: 'INPUT_ERROR', notes: '' })

const voidReasons = computed(() => [
  { label: t('transactions.detail.voidReasonInputError'), value: 'INPUT_ERROR' },
  { label: t('transactions.detail.voidReasonDuplicate'), value: 'DUPLICATE' },
  { label: t('transactions.detail.voidReasonCancelled'), value: 'CANCELLED' },
  { label: t('transactions.detail.voidReasonOther'), value: 'OTHER' },
])

const statusTheme = new Map<string, 'gray' | 'green' | 'red'>([
  ['DRAFT', 'gray'],
  ['POSTED', 'green'],
  ['VOID', 'red'],
])

const statusLabelMap = new Map<string, string>([
  ['DRAFT', t('transactions.status.draft')],
  ['POSTED', t('transactions.status.posted')],
  ['VOID', t('transactions.status.void')],
])

const statusLabel = computed(() => statusLabelMap)
const isAdmin = computed(() => auth.user?.appRole === 'admin')

const isManual = computed(() => detail.value?.templateId == null)

const columns = [
  'minmax(8rem,1.2fr)',
  '5.5rem',
  'minmax(10rem,1.5fr)',
  'minmax(8.5rem,1fr)',
  'minmax(8.5rem,1fr)',
]

async function load() {
  loading.value = true
  try {
    detail.value = await store.getTransaction(route.params.id as string)
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  try {
    await Promise.all([load(), settings.fetchFiscalSettings()])
  } finally {
    gateReady.value = true
  }
})

function onPost() {
  dialog.confirm({
    title: t('transactions.detail.postTitle'),
    message: t('transactions.detail.postMessage', { description: detail.value?.description }),
    onConfirm: async () => {
      const posted = isManual.value
        ? await journals.postManualJournal(detail.value!.id)
        : await store.postTransaction(detail.value!.id)
      if (!posted) {
        throw new Error(
          store.error ||
            journals.error ||
            t('transactions.errors.postTransaction'),
        )
      }
      toast.success(t('transactions.form.postedSuccess'))
      detail.value = posted
    },
  })
}

function onDelete() {
  dialog.danger({
    title: t('transactions.detail.deleteTitle'),
    message: t('transactions.detail.deleteMessage', { description: detail.value?.description }),
    onConfirm: async () => {
      const ok = await store.deleteTransaction(detail.value!.id)
      if (!ok) throw new Error(store.error || t('transactions.errors.deleteTransaction'))
      toast.success(t('transactions.detail.deletedSuccess'))
      router.replace({ name: 'Transactions' })
    },
  })
}

async function onVoid(): Promise<boolean> {
  const posted = await store.voidTransaction(detail.value!.id, {
    reason: voidForm.value.reason,
    notes: voidForm.value.notes.trim() || null,
  })
  if (!posted) {
    toast.error(store.error || t('transactions.errors.voidTransaction'))
    return false
  }
  toast.success(t('transactions.detail.voidedSuccess'))
  detail.value = posted
  return true
}

const voiding = ref(false)

async function onVoidAction(close: () => void) {
  if (voiding.value) return
  voiding.value = true
  try {
    const ok = await onVoid()
    if (ok) {
      voidOpen.value = false
      close()
    }
  } finally {
    voiding.value = false
  }
}

function openPrintView() {
  if (!detail.value) return
  router.push({ name: 'TransactionPrint', params: { id: detail.value.id } })
}

const showLinks = ref(false)

function openGeneralLedger() {
  if (!detail.value?.transactionNumber) return
  router.push({
    name: 'ReportGeneralLedger',
    query: {
      from_date: detail.value.transactionDate,
      to_date: detail.value.transactionDate,
      ref_type: isManual.value ? 'MANUAL_JOURNAL' : 'TRANSACTION',
      ref_name: detail.value.transactionNumber,
    },
  })
}

const viewOptions = computed(() => [
  {
    label: t('transactions.detail.openGeneralLedger'),
    icon: 'lucide-book-open',
    onClick: openGeneralLedger,
  },
])

const headerActions = computed(() => [
  {
    label: t('transactions.links.title'),
    icon: 'lucide-link-2',
    onClick: () => {
      showLinks.value = true
    },
  },
  ...(detail.value?.status === 'DRAFT'
    ? [
        {
          label: t('transactions.detail.edit'),
          icon: 'lucide-pencil',
          onClick: () => {
            router.push({
              name: isManual.value ? 'ManualJournalEdit' : 'TransactionEdit',
              params: { id: detail.value?.id },
            })
          },
        },
        {
          label: t('transactions.detail.delete'),
          icon: 'lucide-trash-2',
          theme: 'red' as const,
          disabled: !isAdmin.value,
          onClick: onDelete,
        },
      ]
    : []),
  ...(detail.value?.status === 'POSTED' && !detail.value?.closingEntry
    ? [
        {
          label: t('transactions.detail.void'),
          icon: 'lucide-x',
          theme: 'red' as const,
          disabled: !isAdmin.value,
          onClick: () => {
            voidOpen.value = true
          },
        },
      ]
    : []),
])

</script>

<template>
  <AppPageHeader
    :title="detail?.transactionNumber || t('transactions.detail.fallbackTitle')"
    :parent="{ label: t('nav.transactions'), route: { name: 'Transactions' } }"
  >
    <template #leading>
      <template v-if="detail">
        <StatusPill
          :status="statusLabel.get(detail.status) ?? detail.status"
          :theme="statusTheme.get(detail.status) ?? 'gray'"
        />
        <Badge
          v-if="detail.closingEntry"
          :label="t('transactions.detail.closing')"
          theme="violet"
          variant="subtle"
        />
      </template>
    </template>
    <template #actions>
      <template v-if="detail">
        <Button
          variant="subtle"
          theme="gray"
          icon="lucide-printer"
          :label="t('print.open')"
          :tooltip="t('print.open')"
          @click="openPrintView"
        />
        <Dropdown
          v-if="isAdmin && detail.transactionNumber"
          :options="viewOptions"
          align="end"
          :button="{
            label: t('transactions.detail.view'),
            variant: 'subtle',
            theme: 'gray',
          }"
        />
        <Dropdown
          v-if="headerActions.length"
          :options="headerActions"
          align="end"
          :button="{
            icon: 'lucide-ellipsis',
            label: t('transactions.detail.actions'),
            variant: 'subtle',
            theme: 'gray',
          }"
        />
        <Button
          v-if="detail.status === 'DRAFT'"
          variant="solid"
          theme="gray"
          :label="t('transactions.detail.post')"
          @click="onPost"
        />
      </template>
    </template>
    <template #suffix>
      <div v-if="detail" class="flex items-center gap-2">
        <Button
          variant="ghost"
          theme="gray"
          icon="lucide-printer"
          :label="t('print.open')"
          :tooltip="t('print.open')"
          @click="openPrintView"
        />
        <Button
          v-if="isAdmin && detail.transactionNumber"
          variant="ghost"
          theme="gray"
          icon="lucide-book-open"
          :label="t('transactions.detail.openGeneralLedger')"
          :tooltip="t('transactions.detail.openGeneralLedger')"
          @click="openGeneralLedger"
        />
        <Dropdown
          v-if="headerActions.length"
          :options="headerActions"
          align="end"
          :button="{
            icon: 'lucide-ellipsis',
            label: t('transactions.detail.actions'),
            variant: 'subtle',
            theme: 'gray',
          }"
        />
        <Button
          v-if="detail.status === 'DRAFT'"
          variant="ghost"
          theme="gray"
          icon="lucide-send"
          :label="t('transactions.detail.post')"
          :tooltip="t('transactions.detail.post')"
          @click="onPost"
        />
      </div>
    </template>
  </AppPageHeader>

  <div v-if="!gateReady" class="flex flex-1 items-center justify-center py-10">
    <Spinner />
  </div>
  <div v-else class="flex min-h-0 w-full min-w-0 flex-1">
    <ScrollArea orientation="both" class="min-h-0 min-w-0 flex-1" viewport-class="pb-10">
      <div class="mx-auto w-full max-w-[940px] px-3 sm:px-5">
    <StatusPill
      v-if="detail && !isDesktop"
      class="mb-3 mt-4 sm:hidden"
      :status="statusLabel.get(detail.status) ?? detail.status"
      :theme="statusTheme.get(detail.status) ?? 'gray'"
    />

    <div v-if="loading" class="space-y-3 py-5">
      <Skeleton class="h-10" />
      <Skeleton class="h-40" />
    </div>

    <div
      v-else-if="!detail"
      class="rounded-6 border border-outline-gray-1 bg-surface-elevation-2 p-6 text-center"
    >
      <span class="lucide-search size-8 text-ink-gray-4" aria-hidden="true" />
      <p class="mt-2 text-p-sm text-ink-gray-5">
        {{ store.error || t('transactions.detail.notFound') }}
      </p>
    </div>

    <div v-else class="divide-y divide-outline-gray-1">
      <FormSection>
        <FieldTooltip :text="t('transactions.form.templateDescription')">
          <FormControl size="md"
            :model-value="detail.templateName || t('transactions.manual.manualJournal')"
            disabled
            required
          >
            <template #label>
              <FieldLabel :label="t('transactions.form.template')" required />
            </template>
          </FormControl>
        </FieldTooltip>
        <FieldTooltip :text="t('transactions.form.dateDescription')">
          <div class="space-y-1.5">
            <FormLabel :label="t('transactions.form.date')" required />
            <DatePicker size="md"
              :model-value="detail.transactionDate"
              :format="datePickerFormat"
              disabled
              required
            />
          </div>
        </FieldTooltip>
        <FieldTooltip v-if="fiscalPeriodName" :text="t('transactions.form.fiscalYear')">
          <FormControl size="md"
            :model-value="fiscalPeriodName"
            disabled
            :required="settings.fiscalYearRequired"
          >
            <template #label>
              <FieldLabel
                :label="t('transactions.form.fiscalYear')"
                :required="settings.fiscalYearRequired"
              />
            </template>
          </FormControl>
        </FieldTooltip>
        <FieldTooltip :text="t('transactions.form.amountDescription')">
          <FormControl size="md"
            :model-value="formatMoneyInCurrency(detail.amount, detail.currencyCode)"
            disabled
            required
          >
            <template #label>
              <FieldLabel :label="t('transactions.form.amount')" required />
            </template>
          </FormControl>
        </FieldTooltip>
        <FieldTooltip :text="t('transactions.form.currencyDescription', { base: baseCurrency })">
          <FormControl size="md" :model-value="detail.currencyCode" disabled>
            <template #label>
              <FieldLabel :label="t('transactions.form.currency')" />
            </template>
          </FormControl>
        </FieldTooltip>
        <template v-if="detail.currencyCode && detail.currencyCode !== baseCurrency">
          <FormControl size="md"
            :model-value="`1 ${detail.currencyCode} = ${detail.exchangeRate} ${baseCurrency}`"
            disabled
            required
          >
            <template #label>
              <FieldLabel :label="t('transactions.form.exchangeRate')" required />
            </template>
          </FormControl>
          <FormControl size="md" :model-value="formatMoney(detail.baseAmount)" disabled>
            <template #label>
              <FieldLabel :label="t('transactions.form.baseAmount')" />
            </template>
          </FormControl>
        </template>
        <FieldTooltip :text="t('transactions.form.descriptionDescription')">
          <FormControl size="md" :model-value="detail.description" disabled required>
            <template #label>
              <FieldLabel :label="t('transactions.form.description')" required />
            </template>
          </FormControl>
        </FieldTooltip>
        <FieldTooltip :text="t('transactions.form.referenceDescription')">
          <FormControl size="md" :model-value="detail.referenceNumber || '—'" disabled>
            <template #label>
              <FieldLabel :label="t('transactions.form.referenceNumber')" />
            </template>
          </FormControl>
        </FieldTooltip>
        <FieldTooltip :text="t('transactions.form.notesDescription')">
          <FormControl size="md" :model-value="detail.notes || '—'" disabled>
            <template #label>
              <FieldLabel :label="t('transactions.form.notes')" />
            </template>
          </FormControl>
        </FieldTooltip>
        <template v-if="detail.status === 'VOID'">
          <FormControl size="md" :model-value="detail.voidReason || '—'" disabled>
            <template #label>
              <FieldLabel :label="t('transactions.detail.voidReason')" />
            </template>
          </FormControl>
          <FormControl size="md" v-if="detail.voidNotes" :model-value="detail.voidNotes" disabled>
            <template #label>
              <FieldLabel :label="t('transactions.detail.voidNotes')" />
            </template>
          </FormControl>
        </template>
      </FormSection>

      <FormSection :title="t('transactions.detail.journalEntries')">
        <div class="min-w-0 md:col-span-2">
          <FormLabel
            class="mb-1"
            :label="t('transactions.detail.accountsLabel')"
            required
          />
          <div v-if="detail.entries.length === 0" class="py-6 text-center text-p-sm text-ink-gray-5">
            {{ t('transactions.detail.noJournalEntries') }}
          </div>
          <div
            v-else
            class="overflow-hidden rounded-6 border border-outline-gray-1"
          >
            <ScrollArea orientation="both" class="w-full" viewport-class="pb-1">
            <div class="min-w-fit">
            <List
              :row-height="48"
              :columns="columns"
              divider="full"
              class="min-w-[42.5rem] text-base text-ink-gray-7 tabular-nums list-gap-2 list-row-px-0"
            >
              <ListHead>
                <ListHeaderCell class="px-3">{{ t('transactions.list.journalNumber') }}</ListHeaderCell>
                <ListHeaderCell class="px-3">{{ t('transactions.detail.type') }}</ListHeaderCell>
                <ListHeaderCell class="px-3">{{ t('transactions.form.account') }}</ListHeaderCell>
                <ListHeaderCell class="justify-end text-end px-3">{{ t('transactions.manual.debit') }}</ListHeaderCell>
                <ListHeaderCell class="justify-end text-end px-3">{{ t('transactions.manual.credit') }}</ListHeaderCell>
              </ListHead>
              <ListRows :items="detail.entries" v-slot="{ item }">
                <ListRow :value="item.id" class="min-h-12 w-full">
                  <ListCell class="min-w-0 self-center px-1">
                    <div class="flex h-8 w-full min-w-0 items-center rounded-4 border border-transparent bg-surface-gray-1 px-2.5 text-base leading-tighter text-ink-gray-5">
                      <Tooltip :text="item.journalNumber">
                        <span class="truncate">{{ item.journalNumber }}</span>
                      </Tooltip>
                    </div>
                  </ListCell>
                  <ListCell class="min-w-0 self-center px-1">
                    <div class="flex h-8 w-full min-w-0 items-center rounded-4 border border-transparent bg-surface-gray-1 px-2.5 text-base leading-tighter text-ink-gray-5">
                      <Badge
                        v-if="item.isReversal"
                        :label="t('transactions.detail.reversal')"
                        theme="amber"
                        variant="subtle"
                      />
                      <span v-else>{{ t('transactions.detail.normal') }}</span>
                    </div>
                  </ListCell>
                  <ListCell class="min-w-0 self-center px-1">
                    <div class="flex h-8 w-full min-w-0 items-center rounded-4 border border-transparent bg-surface-gray-1 px-2.5 text-base leading-tighter text-ink-gray-5">
                      <Tooltip :text="`${item.accountCode} — ${item.accountName}`">
                        <span class="truncate">
                          {{ item.accountCode }} — {{ item.accountName }}
                        </span>
                      </Tooltip>
                    </div>
                  </ListCell>
                  <ListCell class="min-w-0 self-center px-1">
                    <div class="flex h-8 w-full min-w-0 items-center justify-end overflow-hidden whitespace-nowrap rounded-4 border border-transparent bg-surface-gray-1 px-2.5 text-base leading-tighter text-ink-gray-5 tabular-nums">
                      {{ item.debitAmount !== '0' ? formatMoney(item.debitAmount) : '' }}
                    </div>
                  </ListCell>
                  <ListCell class="min-w-0 self-center px-1">
                    <div class="flex h-8 w-full min-w-0 items-center justify-end overflow-hidden whitespace-nowrap rounded-4 border border-transparent bg-surface-gray-1 px-2.5 text-base leading-tighter text-ink-gray-5 tabular-nums">
                      {{ item.creditAmount !== '0' ? formatMoney(item.creditAmount) : '' }}
                    </div>
                  </ListCell>
                </ListRow>
              </ListRows>
            </List>
            <div class="hidden border-t border-outline-gray-1 bg-surface-gray-1 md:block">
              <List :columns="columns" class="text-base text-ink-gray-7 tabular-nums list-gap-2 list-row-px-0">
                <ListRow value="totals" class="pointer-events-none">
                  <ListCell />
                  <ListCell />
                  <ListCell />
                  <ListCell class="justify-end px-3">
                    <div class="flex flex-col items-end gap-0.5 py-1">
                      <span class="text-p-xs text-ink-gray-5">{{ t('transactions.list.totalDebit') }}</span>
                      <span class="text-p-sm-medium text-ink-gray-8 tabular-nums">{{ formatMoney(detail.totalDebit) }}</span>
                    </div>
                  </ListCell>
                  <ListCell class="justify-end px-3">
                    <div class="flex flex-col items-end gap-0.5 py-1">
                      <span class="text-p-xs text-ink-gray-5">{{ t('transactions.list.totalCredit') }}</span>
                      <span class="text-p-sm-medium text-ink-gray-8 tabular-nums">{{ formatMoney(detail.totalCredit) }}</span>
                    </div>
                  </ListCell>
                </ListRow>
              </List>
            </div>
            <div class="border-t border-outline-gray-1 bg-surface-gray-1 px-3 py-2 md:hidden">
              <div class="flex flex-col items-end gap-1">
                <div class="flex items-baseline gap-2">
                  <span class="text-p-xs text-ink-gray-5">{{ t('transactions.list.totalDebit') }}</span>
                  <span class="text-p-sm-medium text-ink-gray-8 tabular-nums">{{ formatMoney(detail.totalDebit) }}</span>
                </div>
                <div class="flex items-baseline gap-2">
                  <span class="text-p-xs text-ink-gray-5">{{ t('transactions.list.totalCredit') }}</span>
                  <span class="text-p-sm-medium text-ink-gray-8 tabular-nums">{{ formatMoney(detail.totalCredit) }}</span>
                </div>
              </div>
            </div>
            </div>
            </ScrollArea>
          </div>
        </div>
      </FormSection>

      <FormSection
        v-if="detail.mappings.length > 0"
        :title="t('transactions.form.accountMapping')"
      >
        <div class="space-y-2 md:col-span-2">
          <div
            v-for="mapping in detail.mappings"
            :key="mapping.id"
            class="flex min-w-0 items-center gap-2 py-1"
          >
            <span class="text-p-sm text-ink-gray-5">{{ t('transactions.detail.templateLine') }}</span>
            <span class="lucide-arrow-right size-3.5 text-ink-gray-4" aria-hidden="true" />
            <span class="truncate text-p-sm text-ink-gray-8">
              {{ mapping.accountCode }} — {{ mapping.accountName }}
            </span>
          </div>
        </div>
      </FormSection>

      <FormSection
        v-if="detail.variables.length > 0"
        :title="t('transactions.form.variables')"
      >
        <div class="space-y-2 md:col-span-2">
          <div
            v-for="variable in detail.variables"
            :key="variable.id"
            class="flex min-w-0 flex-col gap-1"
          >
            <code class="text-p-sm text-ink-gray-5">{{ variable.variableName }}</code>
            <FormControl size="md" :model-value="variable.variableValue" disabled />
          </div>
        </div>
      </FormSection>
    </div>

    <ErrorMessage v-if="store.error && !detail" :message="store.error" class="mt-4" />
      </div>
    </ScrollArea>
    <LinkedEntriesPanel
      v-if="showLinks && detail"
      :transaction-id="detail.id"
      :entries="detail.entries"
      :date="detail.transactionDate"
      @close="showLinks = false"
    />
  </div>
  <Dialog
    v-model:open="voidOpen"
    :title="t('transactions.detail.voidTitle')"
    :actions="[
      {
        label: t('shared.cancel'),
        variant: 'outline',
        theme: 'gray',
        onClick: ({ close }) => close(),
      },
      {
        label: t('transactions.detail.voidAction'),
        variant: 'solid',
        theme: 'red',
        iconLeft: 'lucide-x-circle',
        onClick: ({ close }) => onVoidAction(close),
      },
    ]"
  >
    <div class="space-y-4">
      <p class="text-p-sm text-ink-gray-5">
        {{ t('transactions.detail.voidDescription') }}
      </p>
      <FieldTooltip :text="t('transactions.detail.reasonDescription')">
        <Select size="md" v-model="voidForm.reason" :options="voidReasons" required>
          <template #label="{ required }">
            <FieldLabel
              :label="t('transactions.detail.reason')"
              :required="required"
            />
          </template>
        </Select>
      </FieldTooltip>
      <FieldTooltip :text="t('transactions.detail.voidNotesDescription')">
        <Textarea size="md"
          v-model="voidForm.notes"
          :placeholder="t('transactions.form.optional')"
        >
          <template #label="{ required }">
            <FieldLabel
              :label="t('transactions.form.notes')"
              :required="required"
            />
          </template>
        </Textarea>
      </FieldTooltip>
    </div>
  </Dialog>
</template>
