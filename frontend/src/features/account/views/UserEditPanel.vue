<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import {
  Button,
  ErrorMessage,
  MultiSelect,
  Password,
  Select,
  Switch,
  TextInput,
  toast,
} from 'frappe-ui'

import EditPanel from '@/shared/components/EditPanel.vue'
import FormSection from '@/shared/components/FormSection.vue'
import PasswordRules from '@/shared/components/PasswordRules.vue'
import { isUsernameValid } from '@/features/auth/validation'
import { useAccountStore, type AdminUser } from '../store'

const props = defineProps<{
  user: AdminUser | null
}>()

const open = defineModel<boolean>('open', { default: false })
const emit = defineEmits<{
  saved: []
}>()

const store = useAccountStore()
const { t } = useI18n()
const router = useRouter()

const isCreate = computed(() => props.user === null)

const email = ref('')
const username = ref('')
const password = ref('')
const fullName = ref('')
const appRole = ref('user')
const isActive = ref(true)
const roleNames = ref<string[]>([])
const saving = ref(false)
const error = ref('')
const resetPassword = ref('')
const resetting = ref(false)
const resetError = ref('')

const usernameError = computed(() =>
  username.value.trim() && !isUsernameValid(username.value)
    ? t('auth.usernameRules.noSpaces')
    : '',
)

const isDirty = computed(() => {
  const user = props.user
  if (!user) return false
  return (
    fullName.value !== (user.fullName ?? '') ||
    appRole.value !== (user.appRole ?? 'user') ||
    isActive.value !== (user.isActive ?? true) ||
    roleNames.value.join('\0') !== (user.roles ?? []).join('\0')
  )
})

function resetForm() {
  const user = props.user
  email.value = ''
  username.value = ''
  password.value = ''
  fullName.value = user?.fullName ?? ''
  appRole.value = user?.appRole ?? 'user'
  isActive.value = user?.isActive ?? true
  roleNames.value = [...(user?.roles ?? [])]
  error.value = ''
  resetPassword.value = ''
  resetError.value = ''
}

watch(() => props.user, resetForm, { immediate: true })
watch(open, (isOpen) => {
  if (isOpen) resetForm()
})

onMounted(() => store.fetchRoles())

const appRoleOptions = computed(() => [
  { label: t('account.roleUser'), value: 'user' },
  { label: t('account.roleAdmin'), value: 'admin' },
])

const roleOptions = computed(() =>
  store.roles.map((role) => ({ label: role.name, value: role.name })),
)

function openFullEdit() {
  if (!props.user) return
  open.value = false
  router.push({ name: 'UserDetail', params: { id: props.user.id } })
}

async function onResetPassword() {
  if (!props.user || resetting.value) return
  resetting.value = true
  resetError.value = ''
  const ok = await store.resetPassword(props.user.id, resetPassword.value)
  resetting.value = false
  if (!ok) {
    resetError.value = store.error
    return
  }
  resetPassword.value = ''
  toast.success(t('account.passwordReset'))
}

async function onSave() {
  if (saving.value) return
  if (isCreate.value && usernameError.value) return
  saving.value = true
  error.value = ''

  if (props.user) {
    const updated = await store.updateUser(props.user.id, {
      fullName: fullName.value.trim(),
      appRole: appRole.value,
      isActive: isActive.value,
      roleNames: [...roleNames.value],
    })
    saving.value = false
    if (!updated) {
      error.value = store.error
      return
    }
    toast.success(t('account.userUpdated'))
  } else {
    const created = await store.createUser({
      email: email.value.trim(),
      username: username.value.trim(),
      password: password.value,
      fullName: fullName.value.trim(),
      appRole: appRole.value,
      roleNames: [...roleNames.value],
    })
    saving.value = false
    if (!created) {
      error.value = store.error
      return
    }
    toast.success(t('account.userCreated'))
  }

  open.value = false
  emit('saved')
}
</script>

<template>
  <EditPanel
    v-model:open="open"
    :title="isCreate ? t('account.addUser') : t('account.editUser')"
    :subtitle="user?.email"
  >
    <template #header>
      <Button
        v-if="!isCreate"
        variant="ghost"
        size="sm"
        icon-left="lucide-eye"
        :label="t('account.fullEdit')"
        :tooltip="t('tooltip.fullEdit')"
        :disabled="isDirty"
        @click="openFullEdit"
      />
    </template>

    <div class="space-y-4">
      <ErrorMessage v-if="error" :message="error" />

      <Button
        v-if="!isCreate"
        class="lg:hidden"
        variant="ghost"
        size="sm"
        icon-left="lucide-eye"
        :label="t('account.fullEdit')"
        :tooltip="t('tooltip.fullEdit')"
        :disabled="isDirty"
        @click="openFullEdit"
      />

      <div class="divide-y divide-outline-gray-1">
        <FormSection v-if="isCreate" :columns="2">
          <TextInput
            v-model="email"
            :label="t('field.email')"
            type="email"
            placeholder="abdulah@example.com"
            required
            autocomplete="off"
            size="md"
            variant="outline"
          />
          <TextInput
            v-model="username"
            :label="t('field.username')"
            placeholder="abdulah"
            :error="usernameError"
            required
            autocomplete="off"
            size="md"
            variant="outline"
          />
          <Password
            v-model="password"
            :label="t('field.password')"
            placeholder="••••••••"
            required
            autocomplete="new-password"
            size="md"
            variant="outline"
          />
          <PasswordRules :password="password" class="md:col-span-2" />
        </FormSection>

        <FormSection :title="t('account.sections.profile')" :columns="2">
          <TextInput
            v-model="fullName"
            :label="t('account.fullName')"
            placeholder="Abdullah"
            required
            size="md"
            variant="outline"
          />
          <Select
            v-model="appRole"
            :label="t('account.appRole')"
            :options="appRoleOptions"
            size="md"
            variant="outline"
          />
          <MultiSelect
            v-model="roleNames"
            :label="t('account.roleNames')"
            :options="roleOptions"
            :placeholder="t('account.rolesPlaceholder')"
            size="md"
            variant="outline"
          />
          <Switch
            v-if="!isCreate"
            v-model="isActive"
            :label="t('account.isActive')"
          />
        </FormSection>

        <FormSection
          v-if="!isCreate"
          :title="t('account.sections.security')"
          :columns="1"
        >
          <ErrorMessage v-if="resetError" :message="resetError" />
          <Password
            v-model="resetPassword"
            :label="t('account.newPassword')"
            placeholder="••••••••"
            autocomplete="new-password"
            size="md"
            variant="outline"
          />
          <PasswordRules :password="resetPassword" />
          <Button
            variant="subtle"
            theme="gray"
            icon-left="lucide-key-round"
            :label="t('account.resetPassword')"
            :tooltip="t('tooltip.resetPassword')"
            :loading="resetting"
            :disabled="!resetPassword"
            class="justify-self-start"
            @click="onResetPassword"
          />
        </FormSection>
      </div>
    </div>

    <template #footer>
      <Button
        variant="ghost"
        theme="gray"
        :label="t('shared.cancel')"
        @click="open = false"
      />
      <Button
        variant="solid"
        theme="gray"
        class="flex-1"
        :label="isCreate ? t('account.createUser') : t('account.saveChanges')"
        :loading="saving"
        :disabled="isCreate && !!usernameError"
        @click="onSave"
      />
    </template>
  </EditPanel>
</template>
