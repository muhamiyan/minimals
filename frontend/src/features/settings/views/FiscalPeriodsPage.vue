<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import {
  Badge,
  Button,
  Dropdown,
  ScrollArea,
  Spinner,
  Tooltip,
  dialog,
  toast,
} from 'frappe-ui'
import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import {
  List,
  ListCell,
  ListHeaderCell,
  ListRow,
  ListRows,
} from 'frappe-ui/list'

import ListHead from '@/shared/components/ListHead.vue'
import ListIndexCell from '@/shared/components/ListIndexCell.vue'
import ListPaginator from '@/shared/components/ListPaginator.vue'
import ListState from '@/shared/components/ListState.vue'
import { formatDate } from '@/shared/format'

import { useSettingsStore, type FiscalPeriod } from '../store'

const store = useSettingsStore()
const router = useRouter()
const { t } = useI18n()

const loading = ref(false)
const gateReady = ref(false)
const page = ref(1)
const perPage = ref(20)

const periods = computed(() => store.fiscalPeriods)
const pagedPeriods = computed(() =>
  periods.value.slice(
    (page.value - 1) * perPage.value,
    page.value * perPage.value,
  ),
)
const openPeriods = computed(() =>
  periods.value.filter((period) => period.status === 'OPEN'),
)
const closeOptions = computed(() =>
  openPeriods.value.map((period) => ({
    label: period.name,
    icon: 'lucide-lock',
    onClick: () => onClose(period),
  })),
)
const empty = computed(
  () => !loading.value && periods.value.length === 0,
)

const columns = {
  base: ['2rem', 'minmax(7rem,1fr)', 'minmax(5.5rem,1fr)', '2.5rem'],
  lg: [
    '2rem',
    'minmax(10rem,1.5fr)',
    'minmax(10rem,1fr)',
    'minmax(6rem,1fr)',
    '2.5rem',
  ],
}

watch(
  () => periods.value.length,
  (total) => {
    const maxPage = Math.max(1, Math.ceil(total / perPage.value))
    if (page.value > maxPage) page.value = maxPage
  },
)

function onPerPageChange(value: number) {
  perPage.value = value
  page.value = 1
}

function periodRange(period: FiscalPeriod): string {
  return `${formatDate(period.startDate)} — ${formatDate(period.endDate)}`
}

async function loadPeriods() {
  loading.value = true
  await store.fetchFiscalPeriods()
  loading.value = false
}

function goCreate() {
  router.push({ name: 'FiscalPeriodNew' })
}

function goEdit(period: FiscalPeriod) {
  router.push({ name: 'FiscalPeriodEdit', params: { id: period.id } })
}

function rowActions(period: FiscalPeriod) {
  return [
    period.status === 'OPEN'
      ? {
          label: t('settings.fiscalPeriods.close'),
          icon: 'lucide-lock',
          onClick: () => onClose(period),
        }
      : {
          label: t('settings.fiscalPeriods.reopen'),
          icon: 'lucide-lock-open',
          onClick: () => onReopen(period),
        },
    ...(period.closingTransactionId
      ? [
          {
            label: t('settings.fiscalPeriods.viewClosing'),
            icon: 'lucide-book-open',
            onClick: () =>
              router.push({
                name: 'TransactionDetail',
                params: { id: period.closingTransactionId },
              }),
          },
        ]
      : []),
    {
      label: t('settings.fiscalPeriods.edit'),
      icon: 'lucide-pencil',
      onClick: () => goEdit(period),
    },
    {
      label: t('settings.fiscalPeriods.delete'),
      icon: 'lucide-trash-2',
      theme: 'red' as const,
      onClick: () => onDelete(period),
    },
  ]
}

function onClose(period: FiscalPeriod) {
  dialog.confirm({
    title: t('settings.fiscalPeriods.closeTitle'),
    message: t('settings.fiscalPeriods.closeMessage', {
      name: period.name,
    }),
    onConfirm: async () => {
      const updated = await store.closeFiscalPeriod(period.id)
      if (!updated) {
        throw new Error(
          store.fiscalError ||
            t('settings.fiscalPeriods.closeFailed'),
        )
      }
      toast.success(t('settings.fiscalPeriods.closed'))
      await loadPeriods()
    },
  })
}

function onReopen(period: FiscalPeriod) {
  dialog.confirm({
    title: t('settings.fiscalPeriods.reopenTitle'),
    message: t('settings.fiscalPeriods.reopenMessage', {
      name: period.name,
    }),
    onConfirm: async () => {
      const updated = await store.reopenFiscalPeriod(period.id)
      if (!updated) {
        throw new Error(
          store.fiscalError ||
            t('settings.fiscalPeriods.reopenFailed'),
        )
      }
      toast.success(t('settings.fiscalPeriods.reopened'))
      await loadPeriods()
    },
  })
}

function onDelete(period: FiscalPeriod) {
  dialog.danger({
    title: t('settings.fiscalPeriods.deleteTitle'),
    message: t('settings.fiscalPeriods.deleteMessage', {
      name: period.name,
    }),
    onConfirm: async () => {
      const ok = await store.deleteFiscalPeriod(period.id)
      if (!ok) {
        throw new Error(
          store.fiscalError ||
            t('settings.fiscalPeriods.deleteFailed'),
        )
      }
      toast.success(t('settings.fiscalPeriods.deleted'))
      await loadPeriods()
    },
  })
}

onMounted(async () => {
  try {
    await loadPeriods()
  } finally {
    gateReady.value = true
  }
})
</script>

<template>
  <AppPageHeader>
    <template #default>
      <Dropdown
        v-if="openPeriods.length > 1"
        :options="closeOptions"
        align="end"
      >
        <template #trigger>
          <Button
            variant="outline"
            theme="gray"
            icon-left="lucide-lock"
            :label="t('settings.fiscalPeriods.close')"
          />
        </template>
      </Dropdown>
      <Button
        v-else
        variant="outline"
        theme="gray"
        icon-left="lucide-lock"
        :label="t('settings.fiscalPeriods.close')"
        :disabled="openPeriods.length === 0"
        @click="onClose(openPeriods[0])"
      />
      <Button
        variant="solid"
        theme="gray"
        icon-left="lucide-plus"
        :label="t('settings.fiscalPeriods.newPeriod')"
        @click="goCreate"
      />
    </template>
    <template #suffix>
      <Dropdown
        v-if="openPeriods.length > 1"
        :options="closeOptions"
        align="end"
      >
        <template #trigger>
          <Button
            variant="ghost"
            theme="gray"
            icon="lucide-lock"
            :label="t('settings.fiscalPeriods.close')"
            :tooltip="t('settings.fiscalPeriods.close')"
          />
        </template>
      </Dropdown>
      <Button
        v-else
        variant="ghost"
        theme="gray"
        icon="lucide-lock"
        :label="t('settings.fiscalPeriods.close')"
        :tooltip="t('settings.fiscalPeriods.close')"
        :disabled="openPeriods.length === 0"
        @click="onClose(openPeriods[0])"
      />
      <Button
        variant="ghost"
        icon="lucide-plus"
        :label="t('settings.fiscalPeriods.newPeriod')"
        :tooltip="t('settings.fiscalPeriods.newPeriod')"
        @click="goCreate"
      />
    </template>
  </AppPageHeader>

  <div v-if="!gateReady" class="flex justify-center py-10">
    <Spinner />
  </div>
  <div
    v-else
    class="mx-auto flex min-h-[calc(100dvh-7rem)] w-full max-w-5xl flex-col px-5 sm:min-h-[calc(100dvh-3rem)]"
  >
    <div class="flex min-h-0 flex-1 flex-col">
      <div class="min-h-0 flex-1">
        <ListState
          :loading="loading"
          :error="store.fiscalError || null"
          :empty="empty"
          icon="lucide-calendar"
          :empty-message="t('settings.fiscalPeriods.empty')"
        >
          <ScrollArea orientation="both" class="-mx-5 h-full min-h-0" viewport-class="px-5 pb-1">
          <div class="-mx-3 min-w-fit">
          <List
            :row-height="48"
            :columns="columns"
            class="text-base text-ink-gray-7 list-gap-0 list-row-px-3"
          >
            <ListHead>
              <ListHeaderCell class="justify-end pe-2">#</ListHeaderCell>
              <ListHeaderCell>
                {{ t('settings.fiscalPeriods.name') }}
              </ListHeaderCell>
              <ListHeaderCell class="max-lg:hidden">
                {{ t('settings.fiscalPeriods.period') }}
              </ListHeaderCell>
              <ListHeaderCell>
                {{ t('settings.fiscalPeriods.status') }}
              </ListHeaderCell>
              <ListHeaderCell class="sr-only">
                {{ t('settings.fiscalPeriods.actions') }}
              </ListHeaderCell>
            </ListHead>
            <ListRows
              :items="pagedPeriods"
              v-slot="{ item, index }"
            >
              <ListRow :value="item.id" @click="goEdit(item)">
                <ListIndexCell
                  :page="page"
                  :per-page="perPage"
                  :index="index"
                />
                <ListCell>
                  <Tooltip :text="item.name">
                    <span class="max-w-full truncate">{{ item.name }}</span>
                  </Tooltip>
                </ListCell>
                <ListCell class="max-lg:hidden">
                  <Tooltip :text="periodRange(item)">
                    <span class="truncate text-p-sm text-ink-gray-5">
                      {{ periodRange(item) }}
                    </span>
                  </Tooltip>
                </ListCell>
                <ListCell>
                  <Tooltip
                    :text="
                      item.status === 'OPEN'
                        ? t('tooltip.fiscalPeriodOpen')
                        : t('tooltip.fiscalPeriodClosed')
                    "
                  >
                    <Badge
                      :label="
                        item.status === 'OPEN'
                          ? t('settings.fiscalPeriods.open')
                          : t('settings.fiscalPeriods.closedBadge')
                      "
                      :theme="item.status === 'OPEN' ? 'green' : 'gray'"
                      variant="subtle"
                    />
                  </Tooltip>
                </ListCell>
                <ListCell class="justify-end pe-2">
                  <div class="flex items-center justify-end" @click.stop>
                    <Dropdown :options="rowActions(item)" align="end">
                      <Button
                        variant="ghost"
                        theme="gray"
                        icon="lucide-more-horizontal"
                        :label="t('settings.fiscalPeriods.actions')"
                        :tooltip="t('settings.fiscalPeriods.actions')"
                      />
                    </Dropdown>
                  </div>
                </ListCell>
              </ListRow>
            </ListRows>
          </List>
          </div>
          </ScrollArea>

          <template #action>
            <Button
              class="mt-2"
              variant="solid"
              theme="gray"
              icon-left="lucide-plus"
              :label="t('settings.fiscalPeriods.newPeriod')"
              @click="goCreate"
            />
          </template>
        </ListState>
      </div>

      <ListPaginator
        v-if="!loading && !store.fiscalError && !empty"
        class="shrink-0"
        :total="periods.length"
        :page="page"
        :per-page="perPage"
        @update:page="page = $event"
        @update:per-page="onPerPageChange"
      />
    </div>
  </div>
</template>
