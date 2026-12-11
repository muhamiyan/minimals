<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import {
  Badge,
  Button,
  ErrorMessage,
  MultiSelect,
  Password,
  Select,
  Spinner,
  Switch,
  TextInput,
  toast,
} from 'frappe-ui'

import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import PasswordRules from '@/shared/components/PasswordRules.vue'
import { useAccountStore } from '../store'

const store = useAccountStore()
const route = useRoute()
const { t, locale } = useI18n()

const loaded = ref(false)
const mode = ref<'view' | 'edit'>('view')

const user = computed(() => store.currentUser)

const displayName = computed(
  () => user.value?.fullName || user.value?.username || '',
)

const initial = computed(() => displayName.value.charAt(0).toUpperCase() || '?')

const appRoleLabel = computed(() => {
  if (user.value?.appRole === 'admin') return t('account.roleAdmin')
  if (user.value?.appRole) return t('account.roleUser')
  return '–'
})

const createdOnLabel = computed(() => {
  const raw = user.value?.createdOn
  if (!raw) return '–'
  const date = new Date(raw)
  if (Number.isNaN(date.getTime())) return '–'
  return new Intl.DateTimeFormat(locale.value, { dateStyle: 'medium' }).format(
    date,
  )
})

async function load() {
  const ok = await store.fetchUser(String(route.params.id))
  if (ok && route.query.mode === 'edit') mode.value = 'edit'
  loaded.value = true
}

onMounted(() => {
  load()
  store.fetchRoles()
})

// --- Full edit mode (page form) ---

const fullName = ref('')
const appRole = ref('user')
const roleNames = ref<string[]>([])
const isActive = ref(true)
const saving = ref(false)
const formError = ref('')
const resetPassword = ref('')
const resetting = ref(false)
const resetError = ref('')

function initForm() {
  const current = user.value
  if (!current) return
  fullName.value = current.fullName ?? ''
  appRole.value = current.appRole ?? 'user'
  roleNames.value = [...current.roles]
  isActive.value = current.isActive
  resetPassword.value = ''
  resetError.value = ''
  formError.value = ''
}

watch(mode, (next) => {
  if (next === 'edit') initForm()
})

const appRoleOptions = computed(() => [
  { label: t('account.roleUser'), value: 'user' },
  { label: t('account.roleAdmin'), value: 'admin' },
])

const roleOptions = computed(() =>
  store.roles.map((role) => ({ label: role.name, value: role.name })),
)

async function onSave() {
  if (!user.value || saving.value) return
  saving.value = true
  formError.value = ''
  const updated = await store.updateUser(user.value.id, {
    fullName: fullName.value.trim(),
    appRole: appRole.value,
    isActive: isActive.value,
    roleNames: [...roleNames.value],
  })
  saving.value = false
  if (!updated) {
    formError.value = store.error
    return
  }
  toast.success(t('account.userUpdated'))
  mode.value = 'view'
}

async function onResetPassword() {
  if (!user.value || resetting.value) return
  resetting.value = true
  resetError.value = ''
  const ok = await store.resetPassword(user.value.id, resetPassword.value)
  resetting.value = false
  if (!ok) {
    resetError.value = store.error
    return
  }
  resetPassword.value = ''
  toast.success(t('account.passwordReset'))
}
</script>

<template>
  <AppPageHeader :title="displayName || undefined">
    <template #default>
      <Button
        v-if="mode === 'view'"
        variant="outline"
        theme="gray"
        icon-left="lucide-user-pen"
        :label="t('account.editUser')"
        @click="mode = 'edit'"
      />
    </template>
    <template v-if="mode === 'view'" #suffix>
      <Button
        variant="ghost"
        theme="gray"
        icon="lucide-user-pen"
        :label="t('account.editUser')"
        @click="mode = 'edit'"
      />
    </template>
  </AppPageHeader>

  <div v-if="!loaded" class="flex justify-center py-10">
    <Spinner />
  </div>

  <div
    v-else-if="user && mode === 'view'"
    class="mx-auto w-full max-w-2xl space-y-4 px-5 py-6"
  >
    <div>
      <div class="flex flex-col items-center gap-2 text-center">
        <div
          class="flex size-14 items-center justify-center rounded-full bg-surface-gray-3 text-xl-semibold text-ink-gray-8"
          aria-hidden="true"
        >
          {{ initial }}
        </div>
        <div class="min-w-0">
          <div class="truncate text-2xl-semibold text-ink-gray-8">
            {{ displayName }}
          </div>
          <div class="truncate text-p-sm text-ink-gray-5">{{ user.email }}</div>
        </div>
        <div class="flex flex-wrap items-center justify-center gap-2">
          <Badge
            :label="appRoleLabel"
            :theme="user.appRole === 'admin' ? 'blue' : 'gray'"
            variant="subtle"
          />
          <Badge
            :label="user.isActive ? t('account.statusActive') : t('account.statusInactive')"
            :theme="user.isActive ? 'green' : 'gray'"
            variant="subtle"
          />
        </div>
      </div>

      <dl class="mt-4">
        <div class="flex items-center justify-between gap-4 py-2.5">
          <dt class="text-p-sm text-ink-gray-5">{{ t('account.fullName') }}</dt>
          <dd class="truncate text-base-medium text-ink-gray-8">
            {{ user.fullName || user.username }}
          </dd>
        </div>
        <div class="flex items-center justify-between gap-4 py-2.5">
          <dt class="text-p-sm text-ink-gray-5">{{ t('field.username') }}</dt>
          <dd class="truncate text-base-medium text-ink-gray-8">
            {{ user.username }}
          </dd>
        </div>
        <div class="flex items-center justify-between gap-4 py-2.5">
          <dt class="text-p-sm text-ink-gray-5">{{ t('field.email') }}</dt>
          <dd class="truncate text-base-medium text-ink-gray-8">{{ user.email }}</dd>
        </div>
        <div class="flex items-center justify-between gap-4 py-2.5">
          <dt class="text-p-sm text-ink-gray-5">{{ t('account.roleNames') }}</dt>
          <dd class="truncate text-base-medium text-ink-gray-8">
            {{ user.roles.length ? user.roles.join(', ') : '–' }}
          </dd>
        </div>
        <div class="flex items-center justify-between gap-4 py-2.5">
          <dt class="text-p-sm text-ink-gray-5">{{ t('account.createdOn') }}</dt>
          <dd class="text-base-medium text-ink-gray-8">{{ createdOnLabel }}</dd>
        </div>
      </dl>

    </div>
  </div>

  <div
    v-else-if="user"
    class="mx-auto w-full max-w-2xl space-y-4 px-5 py-6"
  >
    <div class="space-y-4">
        <ErrorMessage v-if="formError" :message="formError" />

        <TextInput
          v-model="fullName"
          :label="t('account.fullName')"
          placeholder="Abdullah"
          required
        />

        <Select
          v-model="appRole"
          :label="t('account.appRole')"
          :options="appRoleOptions"
        />

        <MultiSelect
          v-model="roleNames"
          :label="t('account.roleNames')"
          :options="roleOptions"
          :placeholder="t('account.rolesPlaceholder')"
        />

        <Switch
          v-model="isActive"
          :label="t('account.isActive')"
        />

        <div class="space-y-3 border-t border-outline-gray-1 pt-4">
          <div class="text-base-medium text-ink-gray-8">
            {{ t('account.resetPassword') }}
          </div>
          <ErrorMessage v-if="resetError" :message="resetError" />
          <Password
            v-model="resetPassword"
            :label="t('account.newPassword')"
            placeholder="••••••••"
            autocomplete="new-password"
          />
          <PasswordRules :password="resetPassword" />
          <Button
            variant="subtle"
            theme="gray"
            icon-left="lucide-key-round"
            :label="t('account.resetPassword')"
            :loading="resetting"
            :disabled="!resetPassword"
            @click="onResetPassword"
          />
        </div>

        <div class="flex justify-end gap-2">
          <Button
            variant="ghost"
            theme="gray"
            :label="t('shared.cancel')"
            @click="mode = 'view'"
          />
          <Button
            variant="solid"
            theme="gray"
            :label="t('account.saveChanges')"
            :loading="saving"
            @click="onSave"
          />
        </div>
    </div>
  </div>

  <div v-else class="mx-auto w-full max-w-2xl px-5 py-6">
    <ErrorMessage :message="store.error" />
  </div>
</template>
