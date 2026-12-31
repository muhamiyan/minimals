<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import {
  Badge,
  Button,
  ScrollArea,
  Spinner,
  Tooltip,
  toast,
} from 'frappe-ui'
import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import ListState from '@/shared/components/ListState.vue'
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
import StatusPill from '@/shared/components/StatusPill.vue'
import { useListControls } from '@/shared/composables/useListControls'

import { useTemplatesStore, type TemplateListItem } from '../store'

const { t } = useI18n()
const store = useTemplatesStore()
const router = useRouter()
const gateReady = ref(false)

const categoryLabels = computed(
  () =>
    new Map([
      ['INCOME', t('templates.category.income')],
      ['EXPENSE', t('templates.category.expense')],
      ['PAYMENT', t('templates.category.payment')],
      ['RECEIPT', t('templates.category.receipt')],
      ['TRANSFER', t('templates.category.transfer')],
    ]),
)

const typeLabels = computed(
  () =>
    new Map([
      ['SIMPLE', t('templates.type.simple')],
      ['DETAILED', t('templates.type.detailed')],
    ]),
)

const cashFlowLabels = computed(
  () =>
    new Map([
      ['OPERATING', t('templates.cashFlow.operating')],
      ['INVESTING', t('templates.cashFlow.investing')],
      ['FINANCING', t('templates.cashFlow.financing')],
    ]),
)

const empty = computed(
  () => !store.loading && store.items.length === 0,
)

const columns = {
  base: ['2rem', 'minmax(0,1fr)', '6rem'],
  md: [
    '2rem',
    'minmax(9rem,1fr)',
    '5.5rem',
    '7.5rem',
    '6.5rem',
    '5.5rem',
    '6rem',
  ],
  lg: [
    '2rem',
    'minmax(11rem,1.5fr)',
    '5.5rem',
    'minmax(0,1.2fr)',
    '7.5rem',
    '7.5rem',
    '6rem',
    '5.5rem',
    '6rem',
  ],
}

const { perPage, goToPage } = useListControls({
  setPage: (page) => {
    store.page = page
  },
  fetch: (query) => {
    store.list({
      page: store.page,
      perPage: query.perPage,
    })
  },
})

function goCreate() {
  router.push({ name: 'TemplateNew' })
}

function openInstallWizard() {
  router.push({
    name: 'ImportWizard',
    query: { type: 'templates', preset: 'default' },
  })
}

async function openRow(item: TemplateListItem) {
  if (item.isSystem) {
    toast.warning(t('templates.list.systemCannotEdit'))
    return
  }
  router.push({ name: 'TemplateEdit', params: { id: item.id } })
}

onMounted(async () => {
  try {
    await Promise.all([
      store.list({ page: 1, perPage: perPage.value }),
      store.fetchDefaultsStatus(),
    ])
  } finally {
    gateReady.value = true
  }
})
</script>

<template>
  <AppPageHeader>
    <template #actions>
      <Button
        v-if="!store.defaultsApplied"
        variant="subtle"
        theme="gray"
        icon-left="lucide-download"
        :label="t('templates.list.installDefaults')"
        :tooltip="t('tooltip.installDefaults')"
        @click="openInstallWizard"
      />
      <Button
        variant="solid"
        icon-left="lucide-plus"
        :label="t('templates.list.newTemplate')"
        :tooltip="t('tooltip.newTemplate')"
        @click="goCreate"
      />
    </template>
    <template #suffix>
      <Button
        v-if="!store.defaultsApplied"
        variant="ghost"
        theme="gray"
        icon="lucide-download"
        :label="t('templates.list.installDefaults')"
        :tooltip="t('tooltip.installDefaults')"
        @click="openInstallWizard"
      />
      <Button
        variant="ghost"
        theme="gray"
        icon="lucide-plus"
        :label="t('templates.list.newTemplate')"
        :tooltip="t('tooltip.newTemplate')"
        @click="goCreate"
      />
    </template>
  </AppPageHeader>

  <div v-if="!gateReady" class="flex justify-center py-10">
    <Spinner />
  </div>
  <div
    v-else
    class="mx-auto flex min-h-[calc(100dvh-7rem)] w-full max-w-6xl flex-col px-5 sm:min-h-[calc(100dvh-3rem)]"
  >
    <div class="flex min-h-0 flex-1 flex-col">
      <div class="min-h-0 flex-1">
        <ListState
          :loading="store.loading"
          :error="store.error || null"
          :empty="empty"
          icon="lucide-book-open-text"
          :empty-message="t('templates.list.empty')"
        >
          <template #action>
            <Button
              class="mt-2"
              variant="solid"
              theme="gray"
              icon-left="lucide-plus"
              :label="t('templates.list.newTemplate')"
              :tooltip="t('tooltip.newTemplate')"
              @click="goCreate"
            />
          </template>
          <ScrollArea orientation="both" class="-mx-5 h-full min-h-0" viewport-class="px-5 pb-1">
          <div class="-mx-3 min-w-fit">
          <List
            :row-height="48"
            :columns="columns"
            class="text-base text-ink-gray-7 list-gap-0 list-row-px-3"
          >
            <ListHead>
              <ListHeaderCell class="justify-end pe-2">#</ListHeaderCell>
              <ListHeaderCell>{{ t('templates.list.name') }}</ListHeaderCell>
              <ListHeaderCell class="max-md:hidden">{{ t('templates.list.source') }}</ListHeaderCell>
              <ListHeaderCell class="max-lg:hidden">{{ t('templates.list.description') }}</ListHeaderCell>
              <ListHeaderCell class="max-md:hidden">{{ t('templates.editor.category') }}</ListHeaderCell>
              <ListHeaderCell class="max-lg:hidden">{{ t('templates.editor.cashFlowCategory') }}</ListHeaderCell>
              <ListHeaderCell class="max-md:hidden">{{ t('templates.list.type') }}</ListHeaderCell>
              <ListHeaderCell class="max-md:hidden justify-end pe-2">{{ t('templates.list.usage') }}</ListHeaderCell>
              <ListHeaderCell>{{ t('transactions.list.status') }}</ListHeaderCell>
            </ListHead>
            <ListRows :items="store.items" v-slot="{ item, index }">
              <ListRow :value="item.id" @click="openRow(item)">
                <ListIndexCell
                  :page="store.page"
                  :per-page="perPage"
                  :index="index"
                />
                <ListCell>
                  <Tooltip :text="item.name">
                    <span class="max-w-full truncate">{{ item.name }}</span>
                  </Tooltip>
                </ListCell>
                <ListCell class="max-md:hidden">
                  <Tooltip
                    v-if="item.isSystem"
                    :text="t('tooltip.templateSystem')"
                  >
                    <Badge :label="t('templates.list.system')" theme="gray" variant="subtle" />
                  </Tooltip>
                  <Badge
                    v-else
                    :label="t('templates.list.custom')"
                    theme="gray"
                    variant="outline"
                  />
                </ListCell>
                <ListCell class="max-lg:hidden">
                  <Tooltip v-if="item.description" :text="item.description">
                    <span class="truncate text-p-sm text-ink-gray-5">{{ item.description }}</span>
                  </Tooltip>
                  <span v-else class="text-p-sm text-ink-gray-4">—</span>
                </ListCell>
                <ListCell class="max-md:hidden">
                  <span class="truncate text-p-sm text-ink-gray-5">
                    {{ categoryLabels.get(item.category) ?? item.category }}
                  </span>
                </ListCell>
                <ListCell class="max-lg:hidden">
                  <span v-if="item.cashFlowCategory" class="truncate text-p-sm text-ink-gray-5">
                    {{ cashFlowLabels.get(item.cashFlowCategory) ?? item.cashFlowCategory }}
                  </span>
                  <span v-else class="text-p-sm text-ink-gray-4">—</span>
                </ListCell>
                <ListCell class="max-md:hidden">
                  <span class="truncate text-p-sm text-ink-gray-5">
                    {{ typeLabels.get(item.templateType) ?? item.templateType }}
                  </span>
                </ListCell>
                <ListCell class="max-md:hidden justify-end pe-2">
                  <span class="text-p-sm text-ink-gray-5 tabular-nums">{{ item.usageCount }}</span>
                </ListCell>
                <ListCell>
                  <Tooltip
                    :text="
                      item.active
                        ? t('tooltip.templateActive')
                        : t('tooltip.templateInactive')
                    "
                  >
                    <StatusPill
                      :status="item.active ? t('templates.list.active') : t('templates.list.inactive')"
                      :theme="item.active ? 'green' : 'gray'"
                    />
                  </Tooltip>
                </ListCell>
              </ListRow>
            </ListRows>
          </List>
          </div>
          </ScrollArea>
        </ListState>
      </div>

      <ListPaginator
        v-if="!store.loading && !store.error && !empty"
        class="shrink-0"
        :total="store.total"
        :page="store.page"
        :per-page="perPage"
        @update:page="goToPage"
        @update:per-page="perPage = $event"
      />
    </div>
  </div>
</template>
