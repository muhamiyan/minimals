<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import {
  Button,
  Dropdown,
  ErrorMessage,
  MultiSelect,
  Password,
  Select,
  Spinner,
  Switch,
  TextInput,
  dialog,
  toast,
  type DropdownOptions,
} from 'frappe-ui'

import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import FieldLabel from '@/shared/components/FieldLabel.vue'
import FieldTooltip from '@/shared/components/FieldTooltip.vue'
import FormSection from '@/shared/components/FormSection.vue'
import PasswordRules from '@/shared/components/PasswordRules.vue'
import StatusPill from '@/shared/components/StatusPill.vue'
import { useAccountStore } from '../store'

const store = useAccountStore()
const route = useRoute()
const { t } = useI18n()

const loaded = ref(false)
const saving = ref(false)
const formError = ref('')

const user = computed(() => store.currentUser)

const displayName = computed(
  () => user.value?.fullName || user.value?.username || '',
)

const fullName = ref('')
const appRole = ref('user')
const roleNames = ref<string[]>([])
const isActive = ref(true)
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

const isDirty = computed(() => {
  const current = user.value
  if (!current) return false
  return (
    fullName.value !== (current.fullName ?? '') ||
    appRole.value !== (current.appRole ?? 'user') ||
    isActive.value !== current.isActive ||
    roleNames.value.join('\0') !== (current.roles ?? []).join('\0')
  )
})

const appRoleOptions = computed(() => [
  { label: t('account.roleUser'), value: 'user' },
  { label: t('account.roleAdmin'), value: 'admin' },
])

const roleOptions = computed(() =>
  store.roles.map((role) => ({ label: role.name, value: role.name })),
)

async function load() {
  loaded.value = false
  const ok = await store.fetchUser(String(route.params.id))
  if (ok) initForm()
  loaded.value = true
}

onMounted(() => {
  load()
  store.fetchRoles()
})

watch(() => route.params.id, load)

function onSave() {
  if (!user.value || saving.value || !isDirty.value) return
  dialog.confirm({
    title: t('shared.confirmSaveTitle'),
    message: t('shared.confirmSaveMessage'),
    confirmLabel: t('account.saveChanges'),
    cancelLabel: t('shared.cancel'),
    onConfirm: async () => {
      await persistUser()
    },
  })
}

async function persistUser() {
  if (!user.value || saving.value || !isDirty.value) return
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
  initForm()
  toast.success(t('account.userUpdated'))
}

const useFullWidth = ref(false)

const containerClass = computed(() =>
  useFullWidth.value
    ? 'mx-auto w-full px-0 pb-10 sm:px-5'
    : 'mx-auto w-full max-w-[940px] px-3 pb-10 sm:px-5',
)

function printPage() {
  window.print()
}

function toggleWidth() {
  useFullWidth.value = !useFullWidth.value
}

function scrollToSecurity() {
  document
    .getElementById('security')
    ?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

async function copy(value: string) {
  try {
    await navigator.clipboard.writeText(value)
    toast.success(t('account.copied'))
  } catch {
    toast.error(t('error.generic'))
  }
}

const viewOptions = computed<DropdownOptions>(() => [
  {
    label: useFullWidth.value
      ? t('account.formWidth')
      : t('account.fullWidth'),
    icon: useFullWidth.value ? 'lucide-minimize-2' : 'lucide-maximize-2',
    onClick: toggleWidth,
  },
])

const actionOptions = computed<DropdownOptions>(() => {
  const current = user.value
  if (!current) return []
  return [
    {
      label: current.isActive
        ? t('account.deactivate')
        : t('account.activate'),
      icon: current.isActive ? 'lucide-user-x' : 'lucide-user-check',
      onClick: () => {
        isActive.value = !isActive.value
      },
    },
    {
      label: t('account.resetPassword'),
      icon: 'lucide-key-round',
      onClick: scrollToSecurity,
    },
    {
      group: t('account.copy'),
      options: [
        {
          label: t('account.copyEmail'),
          onClick: () => copy(current.email),
        },
        {
          label: t('account.copyId'),
          onClick: () => copy(current.id),
        },
      ],
    },
  ]
})

const mobileOptions = computed<DropdownOptions>(() => [
  { label: t('account.print'), icon: 'lucide-printer', onClick: printPage },
  ...viewOptions.value,
  ...actionOptions.value,
])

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
  <AppPageHeader
    :title="displayName || undefined"
    :parent="{ label: t('nav.users'), route: { name: 'Users' } }"
  >
    <template #leading>
      <StatusPill
        v-if="user"
        :status="user.isActive ? t('account.statusActive') : t('account.statusInactive')"
        :theme="user.isActive ? 'green' : 'gray'"
      />
    </template>
    <template #default>
      <template v-if="user">
        <Button
          variant="subtle"
          theme="gray"
          icon="lucide-printer"
          :label="t('account.print')"
          :tooltip="t('account.print')"
          @click="printPage"
        />
        <Dropdown :options="viewOptions" align="end">
          <template #trigger>
            <Button variant="subtle" theme="gray" :label="t('account.view')" />
          </template>
        </Dropdown>
        <Dropdown :options="actionOptions" align="end">
          <template #trigger>
            <Button
              variant="subtle"
              theme="gray"
              icon="lucide-ellipsis"
              :label="t('account.actions')"
              :tooltip="t('account.actions')"
            />
          </template>
        </Dropdown>
        <Button
          variant="solid"
          theme="gray"
          icon-left="lucide-check"
          :label="t('account.saveChanges')"
          :tooltip="t('account.saveChanges')"
          :loading="saving"
          :disabled="!isDirty"
          @click="onSave"
        />
      </template>
    </template>
    <template #suffix>
      <template v-if="user">
        <Dropdown :options="mobileOptions" align="end">
          <template #trigger>
            <Button
              variant="ghost"
              theme="gray"
              icon="lucide-ellipsis"
              :label="t('account.actions')"
              :tooltip="t('account.actions')"
            />
          </template>
        </Dropdown>
        <Button
          variant="ghost"
          theme="gray"
          icon="lucide-check"
          :label="t('account.saveChanges')"
          :tooltip="t('account.saveChanges')"
          :loading="saving"
          :disabled="!isDirty"
          @click="onSave"
        />
      </template>
    </template>
  </AppPageHeader>

  <div v-if="!loaded" class="flex justify-center py-10">
    <Spinner />
  </div>

  <div v-else-if="user" :class="containerClass">
    <StatusPill
      class="mb-3 mt-4 sm:hidden"
      :status="user.isActive ? t('account.statusActive') : t('account.statusInactive')"
      :theme="user.isActive ? 'green' : 'gray'"
    />
    <ErrorMessage v-if="formError" :message="formError" />

    <div class="divide-y divide-outline-gray-1">
      <FormSection :title="t('account.sections.profile')" :columns="2">
        <FieldTooltip :text="t('account.fullNameDesc')">
          <TextInput
            v-model="fullName"
            placeholder="Abdullah"
            required
            size="md"
            variant="outline"
          >
            <template #label="{ required }">
              <FieldLabel
                :label="t('account.fullName')"
                :required="required"
              />
            </template>
          </TextInput>
        </FieldTooltip>
        <FieldTooltip :text="t('account.appRoleDesc')">
          <Select
            v-model="appRole"
            :options="appRoleOptions"
            size="md"
            variant="outline"
          >
            <template #label="{ required }">
              <FieldLabel
                :label="t('account.appRole')"
                :required="required"
              />
            </template>
          </Select>
        </FieldTooltip>
        <FieldTooltip :text="t('account.roleNamesDesc')">
          <MultiSelect
            v-model="roleNames"
            :options="roleOptions"
            :placeholder="t('account.rolesPlaceholder')"
            size="md"
            variant="outline"
          >
            <template #label="{ required }">
              <FieldLabel
                :label="t('account.roleNames')"
                :required="required"
              />
            </template>
          </MultiSelect>
        </FieldTooltip>
        <FieldTooltip
          :text="t('account.isActiveDesc')"
          wrapper-class="w-auto"
        >
          <Switch size="md"
            v-model="isActive"
            class="[&>div]:flex-col [&>div]:items-start [&>div]:justify-start [&>div]:gap-y-1.5"
          >
            <template #label="{ required }">
              <FieldLabel
                :label="t('account.isActive')"
                :required="required"
              />
            </template>
          </Switch>
        </FieldTooltip>
    </FormSection>

      <FormSection
        id="security"
        :title="t('account.sections.security')"
        :columns="2"
      >
        <ErrorMessage
          v-if="resetError"
          :message="resetError"
          class="md:col-span-2"
        />
        <FieldTooltip :text="t('account.newPasswordDesc')">
          <Password
            v-model="resetPassword"
            placeholder="••••••••"
            autocomplete="new-password"
            size="md"
            variant="outline"
          >
            <template #label="{ required }">
              <FieldLabel
                :label="t('account.newPassword')"
                :required="required"
              />
            </template>
          </Password>
        </FieldTooltip>
        <PasswordRules :password="resetPassword" />
        <Button
          variant="subtle"
          theme="gray"
          icon-left="lucide-key-round"
          :label="t('account.resetPassword')"
          :tooltip="t('tooltip.resetPassword')"
          :loading="resetting"
          :disabled="!resetPassword"
          class="justify-self-start md:col-span-2"
          @click="onResetPassword"
        />
      </FormSection>
    </div>
  </div>

  <div v-else class="mx-auto w-full max-w-2xl px-5 py-6">
    <ErrorMessage :message="store.error" />
  </div>
</template>
