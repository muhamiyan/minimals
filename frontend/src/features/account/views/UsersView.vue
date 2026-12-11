<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Badge, Button, Spinner } from 'frappe-ui'
import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import {
  List,
  ListCell,
  ListHeaderCell,
  ListRow,
  ListRows,
} from 'frappe-ui/list'

import ListFoot from '@/shared/components/ListFoot.vue'
import ListHead from '@/shared/components/ListHead.vue'
import ListIndexCell from '@/shared/components/ListIndexCell.vue'
import ListState from '@/shared/components/ListState.vue'
import ListToolbar from '@/shared/components/ListToolbar.vue'
import { useListControls } from '@/shared/composables/useListControls'

import { useAuthStore } from '@/features/auth/store'
import { useAccountStore, type AdminUser } from '../store'
import UserDetailDialog from './UserDetailDialog.vue'
import UserFormDialog from './UserFormDialog.vue'

const store = useAccountStore()
const auth = useAuthStore()
const { t } = useI18n()

const initialLoaded = ref(false)

const gateReady = computed(() => auth.checked && initialLoaded.value)

const empty = computed(
  () => !store.loading && store.items.length === 0,
)

const columns = {
  base: ['2.5rem', 'minmax(0,1fr)', '5rem', '5rem', '2.5rem'],
  md: ['3rem', 'minmax(0,2fr)', '6rem', 'minmax(0,1.5fr)', '6.5rem', '3rem'],
}

const { search, perPage, reload: refresh, goToPage } = useListControls({
  setPage: (page) => {
    store.page = page
  },
  fetch: (query) =>
    store.fetchUsers({
      search: query.search,
      page: store.page,
      perPage: query.perPage,
    }),
})

const editOpen = ref(false)
const editing = ref<AdminUser | null>(null)
const detailOpen = ref(false)
const detailUser = ref<AdminUser | null>(null)

function openEdit(user: AdminUser) {
  editing.value = user
  editOpen.value = true
}

function openDetail(user: AdminUser) {
  detailUser.value = user
  detailOpen.value = true
}

function openCreate() {
  editing.value = null
  editOpen.value = true
}

onMounted(async () => {
  await refresh()
  initialLoaded.value = true
})
</script>

<template>
  <AppPageHeader>
    <template #default>
      <Button
        variant="solid"
        theme="gray"
        icon-left="lucide-user-plus"
        :label="t('account.addUser')"
        @click="openCreate"
      />
    </template>
    <template #suffix>
      <Button
        variant="ghost"
        theme="gray"
        icon="lucide-user-plus"
        :label="t('account.addUser')"
        @click="openCreate"
      />
    </template>
  </AppPageHeader>

  <div v-if="!gateReady" class="flex justify-center py-10">
    <Spinner />
  </div>

  <div v-else class="mx-auto w-full max-w-6xl space-y-4 px-5 py-6">
    <p class="text-p-sm text-ink-gray-5">
      {{ t('route.Users.description') }}
    </p>

    <ListToolbar
      v-model:search="search"
      :placeholder="t('account.searchUsers')"
    />

    <div>
      <ListState
        :loading="store.loading"
        :error="store.error"
        :empty="empty"
        icon="lucide-users"
        :empty-message="search ? t('account.noUsersFound') : t('account.noUsers')"
      >
        <List :row-height="32" :columns="columns" class="list-row-px-3">
          <ListHead>
            <ListHeaderCell class="pl-[9px]">
              {{ t('account.columns.no') }}
            </ListHeaderCell>
            <ListHeaderCell>{{ t('account.columns.user') }}</ListHeaderCell>
            <ListHeaderCell>{{ t('account.columns.appRole') }}</ListHeaderCell>
            <ListHeaderCell class="max-md:hidden">
              {{ t('account.columns.roles') }}
            </ListHeaderCell>
            <ListHeaderCell>{{ t('account.columns.status') }}</ListHeaderCell>
            <ListHeaderCell class="sr-only justify-end">
              {{ t('account.columns.actions') }}
            </ListHeaderCell>
          </ListHead>

          <ListRows :items="store.items" v-slot="{ item, index }">
            <ListRow :value="item.id" @click="openDetail(item)">
              <ListIndexCell
                class="pl-[9px]"
                :page="store.page"
                :per-page="store.perPage"
                :index="index"
              />
              <ListCell>
                <div class="flex min-w-0 items-center gap-2">
                  <span class="truncate text-base-medium text-ink-gray-8">
                    {{ item.fullName || item.username }}
                  </span>
                  <span class="truncate text-p-sm text-ink-gray-5">
                    {{ item.email }}
                  </span>
                </div>
              </ListCell>
              <ListCell>
                <Badge
                  :label="item.appRole === 'admin' ? t('account.roleAdmin') : item.appRole ? t('account.roleUser') : '–'"
                  :theme="item.appRole === 'admin' ? 'blue' : 'gray'"
                  variant="subtle"
                />
              </ListCell>
              <ListCell class="max-md:hidden">
                <span class="truncate text-p-sm text-ink-gray-5">
                  {{ item.roles.length ? item.roles.join(', ') : '–' }}
                </span>
              </ListCell>
              <ListCell>
                <Badge
                  :label="item.isActive ? t('account.statusActive') : t('account.statusInactive')"
                  :theme="item.isActive ? 'green' : 'gray'"
                  variant="subtle"
                />
              </ListCell>
              <ListCell class="justify-end">
                <Button
                  variant="ghost"
                  theme="gray"
                  icon="lucide-pencil"
                  :label="t('account.editUser')"
                  @click.stop="openEdit(item)"
                />
              </ListCell>
            </ListRow>
          </ListRows>
          </List>
      </ListState>

      <ListFoot
        v-if="!store.loading && !store.error && !empty"
        v-model:per-page="perPage"
        :total="store.total"
        :page="store.page"
        @update:page="goToPage"
      />
    </div>
  </div>

  <UserDetailDialog v-model:open="detailOpen" :user="detailUser" />
  <UserFormDialog v-model:open="editOpen" :user="editing" @saved="refresh" />
</template>
