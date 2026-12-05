<script setup lang="ts">
import { contentHtml, contentText, contentValue } from '@/shared/siteContent'
import ShimmerPage from '@/shared/components/ShimmerPage.vue'
import { Button } from 'frappe-ui'
import { computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'

import LandingFooter from '@/features/landing/components/LandingFooter.vue'
import LandingNav from '@/features/landing/components/LandingNav.vue'
import { useProgramStore } from '@/features/program/store'

const { t } = useI18n()
const programs = useProgramStore()

const gateReady = computed(() => programs.checked)

const registrationPrograms = computed(() =>
  programs.programs.filter((item) => Boolean(item.registrationUrl)),
)

onMounted(async () => {
  if (!programs.checked) await programs.fetchList()
})
</script>

<template>
  <div id="top" class="flex min-h-screen flex-col bg-surface-base text-ink-gray-8">
    <LandingNav />
    <ShimmerPage v-if="!gateReady" />
    <main v-else class="mx-auto w-full max-w-4xl px-5 py-12">
      <header class="mb-10 max-w-2xl rounded-6 border border-outline-green-2 bg-surface-green-1 px-6 py-6">
        <h1 class="text-4xl-bold text-ink-gray-9">{{ contentText('ppdb.title', t('ppdbPage.title')) }}</h1>
        <p class="mt-3 text-p-base text-ink-gray-6"><span v-html="contentHtml('ppdb.lead', t('ppdbPage.lead'))" /></p>
      </header>

      <div class="mt-6 flex items-center gap-3 rounded-6 border border-outline-green-2 bg-surface-green-1 px-5 py-3">
        <span class="lucide-map-pin size-5 shrink-0 text-ink-green-6" aria-hidden="true" />
        <p class="text-p-sm text-ink-gray-6">
          <span class="font-medium text-ink-gray-8">{{ t('landing.hero.locationLabel') }}</span>
          · {{ contentValue('ppdb.location', t('landing.hero.location')) }}
        </p>
      </div>

      <section class="mt-10">
        <h2 class="text-xl-semibold text-ink-gray-9">{{ t('ppdbPage.programsTitle') }}</h2>
        <p class="mt-2 max-w-xl text-p-sm text-ink-gray-6">{{ t('ppdbPage.formLead') }}</p>

        <div
          v-if="registrationPrograms.length === 1"
          class="mt-6 flex justify-center"
        >
          <div class="w-full max-w-xl rounded-8 border border-outline-green-2 bg-surface-base p-8 text-center">
            <span class="lucide-file-check-2 mx-auto size-8 text-ink-green-6" aria-hidden="true" />
            <h3 class="mt-4 text-lg-semibold text-ink-gray-9">{{ registrationPrograms[0].title }}</h3>
            <p v-if="registrationPrograms[0].level" class="mt-1 text-p-sm text-ink-gray-5">
              {{ registrationPrograms[0].level }}
            </p>
            <p
              v-if="registrationPrograms[0].registrationHours"
              class="mt-3 inline-flex items-center gap-1.5 text-p-sm text-ink-gray-6"
            >
              <span class="lucide-clock size-4 text-ink-green-6" aria-hidden="true" />
              {{ registrationPrograms[0].registrationHours }}
            </p>
            <Button
              class="mt-6"
              :label="t('landing.ppdb.register')"
              :href="registrationPrograms[0].registrationUrl"
              variant="solid"
              theme="green"
              size="lg"
              icon-right="lucide-arrow-up-right"
            />
          </div>
        </div>

        <div v-else-if="registrationPrograms.length > 1" class="mt-6 grid gap-4 sm:grid-cols-2">
          <div
            v-for="item in registrationPrograms"
            :key="item.id"
            class="flex flex-col rounded-8 border border-outline-green-2 bg-surface-base p-6"
          >
            <span class="lucide-file-check-2 size-6 text-ink-green-6" aria-hidden="true" />
            <h3 class="mt-3 text-lg-semibold text-ink-gray-9">{{ item.title }}</h3>
            <p v-if="item.level" class="mt-1 text-p-sm text-ink-gray-5">{{ item.level }}</p>
            <p
              v-if="item.registrationHours"
              class="mt-3 inline-flex items-center gap-1.5 text-p-sm text-ink-gray-6"
            >
              <span class="lucide-clock size-4 text-ink-green-6" aria-hidden="true" />
              {{ item.registrationHours }}
            </p>
            <Button
              class="mt-5 self-start"
              :label="t('landing.ppdb.register')"
              :href="item.registrationUrl"
              variant="solid"
              theme="green"
              icon-right="lucide-arrow-up-right"
            />
          </div>
        </div>

        <div
          v-else
          class="mt-6 flex flex-col items-center rounded-8 border border-outline-green-2 bg-surface-base p-8 text-center"
        >
          <span class="lucide-calendar-x size-8 text-ink-gray-4" aria-hidden="true" />
          <p class="mt-3 text-p-sm text-ink-gray-6">{{ t('ppdbPage.empty') }}</p>
        </div>
      </section>
    </main>
    <LandingFooter class="mt-auto" />
  </div>
</template>