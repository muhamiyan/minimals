<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { Button, Spinner } from 'frappe-ui'

import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import { api } from '@/shared/api'

interface SetupCard {
  key: string
  icon: string
  title: string
  description: string
  action: () => void
  completed: boolean
  tour?: string
}

interface SetupCompletion {
  company: boolean
  fiscalPeriods: boolean
  coa: boolean
  users: boolean
}

const { t } = useI18n()
const router = useRouter()

const gateReady = ref(false)
const completion = ref<SetupCompletion>({
  company: false,
  fiscalPeriods: false,
  coa: false,
  users: false,
})

const cards = computed<SetupCard[]>(() => [
  {
    key: 'company',
    icon: 'lucide-building-2',
    title: t('workspaceSetup.company.title'),
    description: t('workspaceSetup.company.description'),
    action: () => router.push({ name: 'CompanySettings' }),
    completed: completion.value.company,
  },
  {
    key: 'fiscalPeriods',
    icon: 'lucide-calendar-range',
    title: t('workspaceSetup.fiscalPeriods.title'),
    description: t('workspaceSetup.fiscalPeriods.description'),
    action: () => router.push({ name: 'FiscalPeriods' }),
    completed: completion.value.fiscalPeriods,
  },
  {
    key: 'coa',
    icon: 'lucide-wand-sparkles',
    title: t('workspaceSetup.coa.title'),
    description: t('workspaceSetup.coa.description'),
    action: () => {
      router.push({
        name: 'ImportWizard',
        query: { type: 'accounts', preset: 'default' },
      })
    },
    completed: completion.value.coa,
    tour: 'coa-default',
  },
  {
    key: 'users',
    icon: 'lucide-users',
    title: t('workspaceSetup.users.title'),
    description: t('workspaceSetup.users.description'),
    action: () => router.push({ name: 'Users' }),
    completed: completion.value.users,
  },
])

async function loadCompletion() {
  const [company, periods, accounts, users] = await Promise.allSettled([
    api.get('/company'),
    api.get('/company/fiscal-periods'),
    api.get('/coa/accounts', { params: { page: 1, per_page: 1 } }),
    api.get('/account/users', { params: { page: 1, per_page: 1 } }),
  ])
  completion.value = {
    company:
      company.status === 'fulfilled' &&
      String(company.value.data.companyName ?? '').trim() !== '',
    fiscalPeriods:
      periods.status === 'fulfilled' &&
      (periods.value.data.items?.length ?? 0) > 0,
    coa:
      accounts.status === 'fulfilled' &&
      Number(accounts.value.data.total ?? 0) > 0,
    users:
      users.status === 'fulfilled' &&
      Number(users.value.data.total ?? 0) > 1,
  }
}

onMounted(async () => {
  try {
    await loadCompletion()
  } finally {
    gateReady.value = true
  }
})
</script>

<template>
  <AppPageHeader />

  <div class="mx-auto w-full max-w-4xl px-3 pt-5 pb-10 sm:px-5">
    <section>
      <h2 class="text-lg-semibold text-ink-gray-8">
        {{ t('workspaceSetup.title') }}
      </h2>
      <p class="mt-1 text-p-sm text-ink-gray-6">
        {{ t('workspaceSetup.subtitle') }}
      </p>

      <div v-if="!gateReady" class="flex justify-center py-10">
        <Spinner />
      </div>
      <div v-else class="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <div
          v-for="card in cards"
          :key="card.key"
          :data-tour="card.tour"
          class="flex flex-col rounded-6 border border-outline-gray-1 p-4 text-ink-gray-8"
        >
          <span
            v-if="card.completed"
            class="lucide-circle-check-big size-5 text-ink-green-5"
            aria-hidden="true"
          />
          <span v-else class="size-5" :class="card.icon" aria-hidden="true" />
          <h3 class="mt-4 text-base-medium">{{ card.title }}</h3>
          <p class="mt-2 text-p-sm text-ink-gray-7">{{ card.description }}</p>
          <div v-if="!card.completed" class="mt-auto flex gap-2 pt-4">
            <Button
              variant="ghost"
              theme="gray"
              :label="t('workspaceSetup.setUp')"
              @click="card.action()"
            />
          </div>
        </div>
      </div>
    </section>
  </div>
</template>
