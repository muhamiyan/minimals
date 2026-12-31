<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { Badge, Button, ScrollArea, Spinner, Tooltip } from 'frappe-ui'
import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import {
  List,
  ListCell,
  ListHeaderCell,
  ListHeaderCellSort,
  ListRow,
  ListRows,
} from 'frappe-ui/list'

import ExportDialog, {
  type ExportColumn,
} from '@/shared/components/ExportDialog.vue'
import FilterDropdown from '@/shared/components/FilterDropdown.vue'
import ListPaginator from '@/shared/components/ListPaginator.vue'
import ListHead from '@/shared/components/ListHead.vue'
import ListIndexCell from '@/shared/components/ListIndexCell.vue'
import ListState from '@/shared/components/ListState.vue'
import StatusPill from '@/shared/components/StatusPill.vue'
import type { FilterField, FilterRow } from '@/shared/components/filter-types'
import { useListControls } from '@/shared/composables/useListControls'

import { useAuthStore } from '@/features/auth/store'
import { useAccountStore, type AdminUser, type UserQuery } from '../store'
import UserEditPanel from './UserEditPanel.vue'

const store = useAccountStore()
const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const { t } = useI18n()

const initialLoaded = ref(false)

const gateReady = computed(() => auth.checked && initialLoaded.value)

const filters = ref<FilterRow[]>([])
const sort = ref<{ fieldname: string; direction: 'asc' | 'desc' } | null>(null)

const empty = computed(() => !store.loading && store.items.length === 0)

function filtersToQuery(rows: FilterRow[]): UserQuery {
  const query: UserQuery = {}
  for (const row of rows) {
    if (row.condition !== '=' || row.value == null) continue
    if (row.fieldname === 'appRole') query.appRole = String(row.value)
    else if (row.fieldname === 'isActive')
      query.isActive = String(row.value) === 'true'
    else if (row.fieldname === 'role') query.role = String(row.value)
  }
  return query
}

const filterFields = computed<FilterField[]>(() => [
  {
    fieldname: 'appRole',
    label: t('account.appRole'),
    fieldtype: 'Select',
    conditions: ['='],
    options: [
      { label: t('account.roleAdmin'), value: 'admin' },
      { label: t('account.roleUser'), value: 'user' },
    ],
  },
  {
    fieldname: 'isActive',
    label: t('account.columns.status'),
    fieldtype: 'Select',
    conditions: ['='],
    options: [
      { label: t('account.statusActive'), value: 'true' },
      { label: t('account.statusInactive'), value: 'false' },
    ],
  },
  {
    fieldname: 'role',
    label: t('account.roleNames'),
    fieldtype: 'Select',
    conditions: ['='],
    options: store.roles.map((role) => ({ label: role.name, value: role.name })),
  },
])

const columns = {
  base: ['2rem', 'minmax(0,1fr)', 'minmax(5rem,1fr)', 'minmax(5rem,1fr)'],
  md: [
    '2rem',
    'minmax(8rem,2fr)',
    'minmax(6rem,1fr)',
    'minmax(8rem,1.5fr)',
    'minmax(6.5rem,1fr)',
  ],
}

const { perPage, reload: refresh, goToPage } = useListControls({
  setPage: (page) => {
    store.page = page
  },
  fetch: (query) =>
    store.fetchUsers({
      search: query.search,
      page: store.page,
      perPage: query.perPage,
      ...filtersToQuery(filters.value),
      sort: sort.value?.fieldname,
      order: sort.value?.direction,
    }),
})

function sortDirection(fieldname: string): 'asc' | 'desc' | null {
  return sort.value?.fieldname === fieldname ? sort.value.direction : null
}

async function onSort(fieldname: string) {
  const direction =
    sort.value?.fieldname === fieldname && sort.value.direction === 'asc'
      ? 'desc'
      : 'asc'
  sort.value = { fieldname, direction }
  store.page = 1
  await refresh()
}

const isFiltered = computed(() => filters.value.length > 0)

async function onFiltersChange(rows: FilterRow[]) {
  filters.value = rows
  store.page = 1
  await refresh()
}

async function clearFilters() {
  filters.value = []
  store.page = 1
  await refresh()
}

function filterLabel(row: FilterRow): string {
  const field = filterFields.value.find(
    (candidate) => candidate.fieldname === row.fieldname,
  )
  const option = field?.options?.find(
    (candidate) => String(candidate.value) === String(row.value),
  )
  return `${field?.label ?? row.fieldname}: ${option?.label ?? String(row.value)}`
}

async function removeFilter(id: string) {
  await onFiltersChange(filters.value.filter((row) => row.id !== id))
}

function queryRow(fieldname: string, value: string): FilterRow {
  return { id: `query:${fieldname}:${value}`, fieldname, condition: '=', value }
}

/** Search and deep links carry intent in the query; apply it, then clear it. */
async function consumeQuery(): Promise<boolean> {
  const q = route.query
  const rows: FilterRow[] = []
  if (typeof q.appRole === 'string' && q.appRole)
    rows.push(queryRow('appRole', q.appRole))
  if (typeof q.status === 'string' && q.status)
    rows.push(queryRow('isActive', q.status))
  if (typeof q.role === 'string' && q.role) rows.push(queryRow('role', q.role))
  const wantsCreate = q.new === '1'
  if (!rows.length && !wantsCreate) return false

  if (rows.length) {
    filters.value = rows
    store.page = 1
  }
  if (wantsCreate) openCreate()

  const rest = { ...q }
  delete rest.new
  delete rest.appRole
  delete rest.status
  delete rest.role
  await router.replace({ query: rest })
  return rows.length > 0
}

watch(
  () => route.query,
  async () => {
    if (!initialLoaded.value) return
    if (await consumeQuery()) await refresh()
  },
)

const exportOpen = ref(false)
const exportRows = ref<AdminUser[]>([])
const exporting = ref(false)

const exportColumns = computed<ExportColumn[]>(() => [
  { key: 'fullName', label: t('account.fullName') },
  { key: 'username', label: t('field.username') },
  { key: 'email', label: t('field.email') },
  { key: 'appRole', label: t('account.appRole') },
  { key: 'roles', label: t('account.roleNames') },
  { key: 'isActive', label: t('account.isActive') },
  { key: 'createdOn', label: t('account.createdOn') },
])

async function openExport() {
  exporting.value = true
  const rows = await store.fetchAllUsers({
    ...filtersToQuery(filters.value),
    sort: sort.value?.fieldname,
    order: sort.value?.direction,
  })
  exporting.value = false
  if (!rows.length) return
  exportRows.value = rows
  exportOpen.value = true
}

const createOpen = ref(false)

function openUser(user: AdminUser) {
  void router.push({ name: 'UserDetail', params: { id: user.id } })
}

function openCreate() {
  createOpen.value = true
}

onMounted(async () => {
  store.fetchRoles()
  await consumeQuery()
  await refresh()
  initialLoaded.value = true
})
</script>

<template>
  <AppPageHeader>
    <template #default>
      <Button
        variant="subtle"
        theme="gray"
        :label="t('shared.export')"
        :tooltip="t('tooltip.export')"
        :loading="exporting"
        :disabled="!store.items.length"
        @click="openExport"
      />
      <FilterDropdown
        v-model="filters"
        :fields="filterFields"
        @change="onFiltersChange"
      />
      <Button
        variant="solid"
        theme="gray"
        icon-left="lucide-user-plus"
        :label="t('account.addUser')"
        :tooltip="t('tooltip.addUser')"
        @click="openCreate"
      />
    </template>
    <template #suffix>
      <Button
        variant="ghost"
        theme="gray"
        icon="lucide-download"
        :label="t('shared.export')"
        :tooltip="t('tooltip.export')"
        :loading="exporting"
        :disabled="!store.items.length"
        @click="openExport"
      />
      <FilterDropdown
        v-model="filters"
        :fields="filterFields"
        icon-only
        @change="onFiltersChange"
      />
      <Button
        variant="ghost"
        theme="gray"
        icon="lucide-user-plus"
        :label="t('account.addUser')"
        :tooltip="t('tooltip.addUser')"
        @click="openCreate"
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
    <div class="flex min-h-0 flex-1 items-stretch gap-4">
      <div class="flex min-h-0 min-w-0 flex-1 flex-col">
        <div
          v-if="filters.length"
          class="flex shrink-0 flex-wrap items-center gap-1.5 pb-2"
        >
          <div
            v-for="row in filters"
            :key="row.id"
            class="inline-flex min-w-0 items-center gap-1 rounded-4 bg-surface-gray-2 py-0.5 pe-1 ps-2 text-sm text-ink-gray-7"
          >
            <span class="truncate">{{ filterLabel(row) }}</span>
            <Button
              icon="lucide-x"
              variant="ghost"
              size="xs"
              :label="t('shared.removeFilter')"
              @click="removeFilter(row.id)"
            />
          </div>
        </div>

        <div class="min-h-0 flex-1">
          <ListState
            :loading="store.loading"
            :error="store.error"
            :empty="empty"
            :icon="isFiltered ? 'lucide-search-x' : 'lucide-users'"
            :empty-message="isFiltered ? t('account.noUsersFound') : t('account.noUsers')"
            :empty-description="isFiltered ? t('account.noUsersFoundHint') : t('account.noUsersHint')"
          >
            <template #action>
              <Button
                v-if="isFiltered"
                class="mt-2"
                :label="t('shared.clearFilters')"
                @click="clearFilters"
              />
              <Button
                v-else
                class="mt-2"
                variant="solid"
                theme="gray"
                icon-left="lucide-user-plus"
                :label="t('account.addUser')"
                @click="openCreate"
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
                <ListHeaderCellSort
                  :direction="sortDirection('fullName')"
                  @click="onSort('fullName')"
                >
                  {{ t('account.columns.user') }}
                </ListHeaderCellSort>
                <ListHeaderCellSort
                  :direction="sortDirection('appRole')"
                  @click="onSort('appRole')"
                >
                  {{ t('account.columns.appRole') }}
                </ListHeaderCellSort>
                <ListHeaderCellSort
                  class="max-md:hidden"
                  :direction="sortDirection('role')"
                  @click="onSort('role')"
                >
                  {{ t('account.columns.roles') }}
                </ListHeaderCellSort>
                <ListHeaderCellSort
                  :direction="sortDirection('isActive')"
                  @click="onSort('isActive')"
                >
                  {{ t('account.columns.status') }}
                </ListHeaderCellSort>
              </ListHead>

              <ListRows :items="store.items" v-slot="{ item, index }">
                <ListRow :value="item.id" @click="openUser(item)">
                  <ListIndexCell
                    :page="store.page"
                    :per-page="store.perPage"
                    :index="index"
                  />
                  <ListCell>
                    <div class="flex min-w-0 items-center gap-2">
                      <Tooltip :text="item.fullName || item.username">
                        <span class="truncate">
                          {{ item.fullName || item.username }}
                        </span>
                      </Tooltip>
                      <Tooltip :text="item.email">
                        <span class="truncate text-p-sm text-ink-gray-5">
                          {{ item.email }}
                        </span>
                      </Tooltip>
                    </div>
                  </ListCell>
                  <ListCell>
                    <Tooltip
                      :text="
                        item.appRole === 'admin'
                          ? t('tooltip.appRoleAdmin')
                          : t('tooltip.appRoleUser')
                      "
                    >
                      <Badge
                        :label="item.appRole === 'admin' ? t('account.roleAdmin') : item.appRole ? t('account.roleUser') : '–'"
                        :theme="item.appRole === 'admin' ? 'blue' : 'gray'"
                        variant="subtle"
                      />
                    </Tooltip>
                  </ListCell>
                  <ListCell class="max-md:hidden">
                    <Tooltip
                      :text="
                        item.roles.length
                          ? item.roles.join(', ')
                          : t('tooltip.roles')
                      "
                    >
                      <span class="truncate">
                        {{ item.roles.length ? item.roles.join(', ') : '–' }}
                      </span>
                    </Tooltip>
                  </ListCell>
                  <ListCell>
                    <Tooltip
                      :text="
                        item.isActive
                          ? t('tooltip.accountActive')
                          : t('tooltip.accountInactive')
                      "
                    >
                      <StatusPill
                        :status="item.isActive ? t('account.statusActive') : t('account.statusInactive')"
                        :theme="item.isActive ? 'green' : 'gray'"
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

      <UserEditPanel
        v-model:open="createOpen"
        :user="null"
        @saved="refresh"
      />
    </div>
  </div>

  <ExportDialog
    v-model:open="exportOpen"
    :rows="exportRows"
    :columns="exportColumns"
    filename="users"
    :title="t('account.exportUsers')"
  />
</template>
