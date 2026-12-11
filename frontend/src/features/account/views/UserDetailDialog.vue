<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { Badge, Button, Dialog } from 'frappe-ui'

import type { AdminUser } from '../store'

const props = defineProps<{
  user: AdminUser | null
}>()

const open = defineModel<boolean>('open', { default: false })

const { t, locale } = useI18n()
const router = useRouter()

const appRoleLabel = computed(() => {
  if (props.user?.appRole === 'admin') return t('account.roleAdmin')
  if (props.user?.appRole) return t('account.roleUser')
  return '–'
})

const createdOnLabel = computed(() => {
  const raw = props.user?.createdOn
  if (!raw) return '–'
  const date = new Date(raw)
  if (Number.isNaN(date.getTime())) return '–'
  return new Intl.DateTimeFormat(locale.value, { dateStyle: 'medium' }).format(
    date,
  )
})

const actions = computed(() => [
  {
    label: t('shared.close'),
    variant: 'subtle' as const,
    theme: 'gray' as const,
    onClick: ({ close }: { close: () => void }) => close(),
  },
])

function openDetailPage() {
  if (!props.user) return
  open.value = false
  router.push({ name: 'UserDetail', params: { id: props.user.id } })
}
</script>

<template>
  <Dialog
    v-model:open="open"
    icon="lucide-user"
    :actions="actions"
  >
    <template #title>
      <div class="flex items-center gap-2">
        <span class="text-2xl-semibold leading-6 text-ink-gray-8">
          {{ t('account.userDetail') }}
        </span>
        <Button
          variant="ghost"
          theme="gray"
          size="sm"
          icon-left="lucide-eye"
          :label="t('account.fullDetail')"
          @click="openDetailPage"
        />
      </div>
    </template>

    <div v-if="user" class="mx-auto w-full max-w-sm">
      <dl>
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
          <dd class="truncate text-base-medium text-ink-gray-8">
            {{ user.email }}
          </dd>
        </div>
        <div class="flex items-center justify-between gap-4 py-2.5">
          <dt class="text-p-sm text-ink-gray-5">{{ t('account.appRole') }}</dt>
          <dd>
            <Badge
              :label="appRoleLabel"
              :theme="user.appRole === 'admin' ? 'blue' : 'gray'"
              variant="subtle"
            />
          </dd>
        </div>
        <div class="flex items-center justify-between gap-4 py-2.5">
          <dt class="text-p-sm text-ink-gray-5">{{ t('account.roleNames') }}</dt>
          <dd class="truncate text-base-medium text-ink-gray-8">
            {{ user.roles.length ? user.roles.join(', ') : '–' }}
          </dd>
        </div>
        <div class="flex items-center justify-between gap-4 py-2.5">
          <dt class="text-p-sm text-ink-gray-5">{{ t('account.columns.status') }}</dt>
          <dd>
            <Badge
              :label="user.isActive ? t('account.statusActive') : t('account.statusInactive')"
              :theme="user.isActive ? 'green' : 'gray'"
              variant="subtle"
            />
          </dd>
        </div>
        <div class="flex items-center justify-between gap-4 py-2.5">
          <dt class="text-p-sm text-ink-gray-5">{{ t('account.createdOn') }}</dt>
          <dd class="text-base-medium text-ink-gray-8">{{ createdOnLabel }}</dd>
        </div>
      </dl>
    </div>
  </Dialog>
</template>
