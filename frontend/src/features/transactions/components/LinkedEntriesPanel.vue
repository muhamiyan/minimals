<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import {
  Badge,
  Button,
  ScrollArea,
  Spinner,
} from 'frappe-ui'
import { Accordion } from 'frappe-ui/experimental'
import { List, ListCell, ListRow } from 'frappe-ui/list'

import StatusPill from '@/shared/components/StatusPill.vue'
import { formatDate, formatMoney } from '@/shared/format'
import { useAuthStore } from '@/features/auth/store'

import {
  useTransactionsStore,
  type JournalEntry,
  type TransactionLink,
} from '../store'

const props = defineProps<{
  transactionId: string
  entries?: JournalEntry[]
  date?: string | null
}>()

const emit = defineEmits<{
  close: []
}>()

const { t } = useI18n()
const auth = useAuthStore()
const store = useTransactionsStore()
const router = useRouter()

const loading = ref(true)
const failed = ref(false)
const links = ref<TransactionLink[]>([])
const openGroups = ref<string[]>([])

const isAdmin = computed(() => auth.user?.appRole === 'admin')

async function load() {
  loading.value = true
  failed.value = false
  const result = await store.getTransactionLinks(props.transactionId)
  if (result === null) {
    failed.value = true
    links.value = []
  } else {
    links.value = result
  }
  openGroups.value = groupOrder.filter((key) => {
    if (key === 'LEDGER_ENTRY') return (props.entries?.length ?? 0) > 0
    return links.value.some((link) => link.type === key)
  })
  loading.value = false
}

const ledgerEntries = computed(() => props.entries ?? [])

const groupOrder = ['LEDGER_ENTRY', 'FISCAL_PERIOD', 'SOURCE_DOCUMENT']

const groupTitles = computed<Record<string, string>>(() => ({
  LEDGER_ENTRY: t('transactions.links.ledgerEntry'),
  FISCAL_PERIOD: t('transactions.links.fiscalPeriod'),
  SOURCE_DOCUMENT: t('transactions.links.sourceDocument'),
}))

const hasAnyData = computed(
  () => ledgerEntries.value.length > 0 || links.value.length > 0,
)

const groupItems = computed(() =>
  groupOrder
    .filter((key) =>
      key === 'LEDGER_ENTRY'
        ? ledgerEntries.value.length > 0
        : links.value.some((link) => link.type === key),
    )
    .map((key) => ({
      value: key,
      title: groupTitles.value[key] ?? key,
    })),
)

function linksFor(type: string): TransactionLink[] {
  return links.value.filter((link) => link.type === type)
}

function groupCount(type: string): number {
  return type === 'LEDGER_ENTRY'
    ? ledgerEntries.value.length
    : linksFor(type).length
}

function openFiscalPeriod(link: TransactionLink) {
  if (!isAdmin.value) return
  emit('close')
  router.push({ name: 'FiscalPeriodEdit', params: { id: link.id } })
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') emit('close')
}

onMounted(() => {
  load()
  window.addEventListener('keydown', onKeydown)
})

onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <aside
    class="fixed inset-0 z-50 flex h-full w-full flex-col border-s border-outline-gray-1 bg-surface-base shadow-2xl md:static md:z-auto md:w-[380px] md:shrink-0 md:shadow-none"
  >
    <header
          class="flex h-12 shrink-0 items-center gap-2 border-b border-outline-gray-1 px-3"
        >
          <h2 class="min-w-0 flex-1 truncate text-lg-semibold text-ink-gray-8">
            {{ t('transactions.links.title') }}
          </h2>
          <Button
            variant="ghost"
            icon="lucide-x"
            :label="t('shared.close')"
            :tooltip="t('shared.close')"
            @click="emit('close')"
          />
        </header>

        <div v-if="loading" class="flex justify-center py-10">
          <Spinner />
        </div>
        <div
          v-else-if="failed"
          class="m-4 space-y-3 rounded-6 border border-outline-gray-1 p-4 text-center"
        >
          <p class="text-p-sm text-ink-gray-5">
            {{ store.error || t('transactions.links.loadFailed') }}
          </p>
          <Button
            variant="subtle"
            theme="gray"
            :label="t('transactions.links.retry')"
            @click="load"
          />
        </div>
        <p
          v-else-if="!hasAnyData"
          class="px-3 py-10 text-center text-p-sm text-ink-gray-4"
        >
          {{ t('transactions.links.empty') }}
        </p>
        <ScrollArea v-else orientation="both" class="min-h-0 flex-1" viewport-class="pb-10">
          <Accordion
            v-model="openGroups"
            type="multiple"
            class="w-full px-2"
            :items="groupItems"
          >
            <template #item-suffix="{ item }">
              <span class="text-sm text-ink-gray-5">
                {{ groupCount(item.value) }}
              </span>
            </template>
            <template #item-content="{ item }">
              <List :columns="['minmax(0,1fr)']">
                <template v-if="item.value === 'LEDGER_ENTRY'">
                  <ListRow
                    v-for="entry in ledgerEntries"
                    :key="entry.id"
                    :value="entry.id"
                  >
                    <ListCell class="py-2.5">
                      <div class="min-w-0 flex-1">
                        <p class="max-w-full truncate text-base text-ink-gray-8">
                          {{ entry.journalNumber }}
                        </p>
                        <p class="mt-1.5 text-sm text-ink-gray-5">
                          {{ formatDate(date) }}
                        </p>
                        <div class="mt-1.5 flex flex-wrap gap-1.5">
                          <Badge
                            v-if="entry.creditAmount !== '0'"
                            :label="`Cr. ${formatMoney(entry.creditAmount)}`"
                            theme="gray"
                            variant="subtle"
                          />
                          <Badge
                            v-else
                            :label="`Dr. ${formatMoney(entry.debitAmount)}`"
                            theme="gray"
                            variant="subtle"
                          />
                          <Badge
                            :label="`${entry.accountCode ?? ''} — ${entry.accountName ?? ''}`"
                            theme="gray"
                            variant="subtle"
                          />
                        </div>
                      </div>
                    </ListCell>
                  </ListRow>
                </template>
                <template v-else-if="item.value === 'FISCAL_PERIOD'">
                  <ListRow
                    v-for="link in linksFor(item.value)"
                    :key="`${link.type}:${link.id}`"
                    :value="link.id"
                    :class="isAdmin ? 'cursor-pointer' : ''"
                    @click="openFiscalPeriod(link)"
                  >
                    <ListCell class="py-2.5">
                      <div class="min-w-0 flex-1">
                        <p class="max-w-full truncate text-base text-ink-gray-8">
                          {{ link.label }}
                        </p>
                        <p class="mt-1.5 text-sm text-ink-gray-5">
                          {{ t('transactions.links.closingEntry') }} ·
                          {{ formatDate(link.startDate) }} — {{ formatDate(link.endDate) }}
                        </p>
                        <div class="mt-1.5 flex flex-wrap gap-1.5">
                          <StatusPill
                            :status="
                              link.status === 'OPEN'
                                ? t('settings.fiscalPeriods.open')
                                : t('settings.fiscalPeriods.closedBadge')
                            "
                            :theme="link.status === 'OPEN' ? 'green' : 'gray'"
                          />
                          <Badge
                            v-if="isAdmin"
                            :label="t('transactions.links.openPeriod')"
                            theme="gray"
                            variant="subtle"
                          />
                        </div>
                      </div>
                    </ListCell>
                  </ListRow>
                </template>
                <template v-else>
                  <ListRow
                    v-for="link in linksFor(item.value)"
                    :key="`${link.type}:${link.id}`"
                    :value="link.id"
                  >
                    <ListCell class="py-2.5">
                      <div class="min-w-0 flex-1">
                        <p class="max-w-full truncate text-base text-ink-gray-8">
                          {{ link.label }}
                        </p>
                        <p class="mt-1.5 break-all text-sm text-ink-gray-5">
                          {{ link.id }}
                        </p>
                        <div class="mt-1.5 flex flex-wrap gap-1.5">
                          <Badge
                            :label="t('transactions.links.sourceDocument')"
                            theme="gray"
                            variant="subtle"
                          />
                        </div>
                      </div>
                    </ListCell>
                  </ListRow>
                </template>
              </List>
            </template>
          </Accordion>
        </ScrollArea>
  </aside>
</template>
