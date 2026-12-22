<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { Badge } from 'frappe-ui'

import PanelCard from '@/shared/components/PanelCard.vue'
import StatTile from '@/shared/components/StatTile.vue'
import { useAuthStore } from '@/features/auth/store'

const auth = useAuthStore()
const { t } = useI18n()

const user = computed(() => auth.user)
</script>

<template>
  <div
    class="mx-auto w-full max-w-4xl space-y-4 px-4 py-6 sm:px-5 md:space-y-6"
  >
    <p class="text-p-sm text-ink-gray-5">
      {{ t('dash.welcomeBack') }}, {{ user?.fullName || user?.username }}
    </p>

    <div class="grid grid-cols-2 gap-3 md:gap-x-8 md:gap-y-6 xl:grid-cols-4">
      <StatTile :label="t('account.appRole')">
        <Badge
          v-if="user?.appRole"
          :label="
            user.appRole === 'admin'
              ? t('account.roleAdmin')
              : t('account.roleUser')
          "
          :theme="user.appRole === 'admin' ? 'blue' : 'gray'"
          variant="subtle"
        />
        <span v-else>–</span>
      </StatTile>
      <StatTile :label="t('account.roleNames')" :value="user?.roles.length ?? 0" />
    </div>

    <PanelCard :title="t('dash.roles')">
      <div class="mt-3 flex flex-wrap gap-2">
        <Badge v-for="role in user?.roles ?? []" :key="role" :label="role" />
        <p
          v-if="!user?.roles?.length"
          class="text-p-sm text-ink-gray-5"
        >
          {{ t('dash.noRoles') }}
        </p>
      </div>
    </PanelCard>
  </div>
</template>
