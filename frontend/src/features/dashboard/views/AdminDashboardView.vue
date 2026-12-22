<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { Badge, Button, ErrorMessage, Spinner } from 'frappe-ui'

import { useAccountStore } from '@/features/account/store'
import { useAuthStore } from '@/features/auth/store'
import PanelCard from '@/shared/components/PanelCard.vue'
import StatTile from '@/shared/components/StatTile.vue'
import { getErrorMessage } from '@/shared/api'

const auth = useAuthStore()
const account = useAccountStore()
const router = useRouter()
const { t } = useI18n()

const user = computed(() => auth.user)
const totals = reactive({ total: 0, admins: 0, active: 0 })
const statsError = ref('')
const statsReady = ref(false)

onMounted(async () => {
  try {
    const [total, admins, active] = await Promise.all([
      account.countUsers(),
      account.countUsers({ appRole: 'admin' }),
      account.countUsers({ isActive: true }),
    ])
    totals.total = total
    totals.admins = admins
    totals.active = active
    await Promise.all([
      auth.fetchRegistrationMode(true),
      account.fetchRoles(),
    ])
  } catch (e) {
    statsError.value = getErrorMessage(e, t('dash.loadStatsFailed'))
  } finally {
    statsReady.value = true
  }
})
</script>

<template>
  <div
    class="mx-auto w-full max-w-4xl space-y-4 px-4 py-6 sm:px-5 md:space-y-6"
  >
    <p class="text-p-sm text-ink-gray-5">
      {{ t('dash.welcomeBack') }}, {{ user?.fullName || user?.username }}
    </p>

    <Spinner v-if="!statsReady" class="mx-auto" />

    <template v-else>
      <div
        class="grid grid-cols-2 gap-3 md:gap-x-8 md:gap-y-6 xl:grid-cols-4"
      >
        <StatTile :label="t('dash.totalUsers')" :value="totals.total">
          <template #action>
            <Button
              icon="lucide-arrow-up-right"
              variant="ghost"
              :label="t('dash.viewUsers')"
              :tooltip="t('dash.viewUsers')"
              :route="{ name: 'Users' }"
            />
          </template>
        </StatTile>
        <StatTile :label="t('dash.admins')" :value="totals.admins">
          <template #action>
            <Button
              icon="lucide-arrow-up-right"
              variant="ghost"
              :label="t('dash.viewAdmins')"
              :tooltip="t('dash.viewAdmins')"
              :route="{ name: 'Users', query: { appRole: 'admin' } }"
            />
          </template>
        </StatTile>
        <StatTile :label="t('dash.activeUsers')" :value="totals.active">
          <template #action>
            <Button
              icon="lucide-arrow-up-right"
              variant="ghost"
              :label="t('dash.viewActiveUsers')"
              :tooltip="t('dash.viewActiveUsers')"
              :route="{ name: 'Users', query: { status: 'true' } }"
            />
          </template>
        </StatTile>
        <StatTile :label="t('dash.registration')">
          <Badge
            :label="
              auth.registrationMode === 'closed'
                ? t('dash.registrationClosed')
                : t('dash.registrationOpen')
            "
            :theme="auth.registrationMode === 'closed' ? 'gray' : 'green'"
          />
        </StatTile>
      </div>

      <div class="grid gap-4 md:gap-8 lg:grid-cols-2">
        <PanelCard :title="t('dash.roles')">
          <div class="mt-3 flex flex-wrap gap-2">
            <Badge
              v-for="role in account.roles"
              :key="role.id"
              :label="role.name"
            />
            <p v-if="!account.roles.length" class="text-p-sm text-ink-gray-5">
              {{ t('dash.noRoles') }}
            </p>
          </div>
        </PanelCard>

        <PanelCard class="flex flex-col justify-between gap-3">
          <div>
            <div class="text-base-medium text-ink-gray-8">
              {{ t('dash.adminConsole') }}
            </div>
            <p class="text-p-sm text-ink-gray-5">
              {{ t('dash.adminConsoleHint') }}
            </p>
          </div>
          <Button
            class="self-start"
            variant="solid"
            theme="gray"
            icon-left="lucide-users"
            :label="t('dash.manageUsers')"
            @click="router.push({ name: 'Users' })"
          />
        </PanelCard>
      </div>
    </template>

    <ErrorMessage v-if="statsError" :message="statsError" />
  </div>
</template>
