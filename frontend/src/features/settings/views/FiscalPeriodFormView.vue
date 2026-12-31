<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import {
  Button,
  DatePicker,
  Dropdown,
  ErrorMessage,
  FormControl,
  FormLabel,
  Spinner,
  dialog,
  toast,
} from 'frappe-ui'

import FieldLabel from '@/shared/components/FieldLabel.vue'
import FieldTooltip from '@/shared/components/FieldTooltip.vue'
import FormSection from '@/shared/components/FormSection.vue'
import StatusPill from '@/shared/components/StatusPill.vue'
import { datePickerFormat } from '@/shared/format'
import AppPageHeader from '@/shared/shell/AppPageHeader.vue'

import { useSettingsStore, type FiscalPeriodPayload } from '../store'

const store = useSettingsStore()
const route = useRoute()
const router = useRouter()
const { t } = useI18n()

const editingId = computed(() =>
  route.name === 'FiscalPeriodEdit' ? String(route.params.id) : null,
)
const isEdit = computed(() => editingId.value !== null)
const gateReady = ref(false)
const saving = ref(false)
const status = ref<'OPEN' | 'CLOSED'>('OPEN')
const useFullWidth = ref(false)
const containerClass = computed(() =>
  useFullWidth.value
    ? 'mx-auto w-full px-3 sm:px-5'
    : 'mx-auto w-full max-w-[940px] px-3 sm:px-5',
)
const statusLabel = computed(() =>
  status.value === 'OPEN'
    ? t('settings.fiscalPeriods.open')
    : t('settings.fiscalPeriods.closedBadge'),
)
const statusTheme = computed(() => (status.value === 'OPEN' ? 'green' : 'gray'))
const form = ref({
  name: '',
  startDate: '',
  endDate: '',
})

const canSubmit = computed(
  () =>
    form.value.name.trim() !== '' &&
    form.value.startDate !== '' &&
    form.value.endDate !== '' &&
    form.value.startDate <= form.value.endDate,
)

function payload(): FiscalPeriodPayload {
  return {
    name: form.value.name.trim(),
    startDate: form.value.startDate,
    endDate: form.value.endDate,
  }
}

function addDaysIso(value: string, days: number): string {
  const date = new Date(`${value}T00:00:00Z`)
  date.setUTCDate(date.getUTCDate() + days)
  return date.toISOString().slice(0, 10)
}

function prefillNextPeriod() {
  const latestEnd = store.fiscalPeriods
    .map((period) => period.endDate)
    .sort()
    .at(-1)
  let start = latestEnd ? addDaysIso(latestEnd, 1) : ''
  if (!start) {
    const year = new Date().getUTCFullYear()
    start = `${year}-01-01`
  }
  const startDate = new Date(`${start}T00:00:00Z`)
  const endDate = new Date(startDate)
  endDate.setUTCFullYear(endDate.getUTCFullYear() + 1)
  endDate.setUTCDate(endDate.getUTCDate() - 1)
  form.value = {
    name: `FY ${startDate.getUTCFullYear()}`,
    startDate: start,
    endDate: endDate.toISOString().slice(0, 10),
  }
}

onMounted(async () => {
  try {
    store.fiscalError = ''
    if (!isEdit.value) {
      await store.fetchFiscalPeriods()
      prefillNextPeriod()
      return
    }
    await store.fetchFiscalPeriods()
    const period = store.fiscalPeriods.find((p) => p.id === editingId.value)
    if (!period) {
      await router.replace({ name: 'FiscalPeriods' })
      return
    }
    status.value = period.status
    form.value = {
      name: period.name,
      startDate: period.startDate,
      endDate: period.endDate,
    }
  } finally {
    gateReady.value = true
  }
})

function submit() {
  if (saving.value || !canSubmit.value) return
  dialog.confirm({
    title: t('shared.confirmSaveTitle'),
    message: t('shared.confirmSaveMessage'),
    confirmLabel: isEdit.value
      ? t('settings.fiscalPeriods.save')
      : t('settings.fiscalPeriods.create'),
    cancelLabel: t('shared.cancel'),
    onConfirm: async () => {
      await persist()
    },
  })
}

async function persist() {
  if (saving.value || !canSubmit.value) return
  saving.value = true
  const result = editingId.value
    ? await store.updateFiscalPeriod(editingId.value, payload())
    : await store.createFiscalPeriod(payload())
  saving.value = false
  if (!result) return
  toast.success(t('settings.fiscalPeriods.saved'))
  await router.push({ name: 'FiscalPeriods' })
}

function onCancel() {
  router.push({ name: 'FiscalPeriods' })
}

function toggleWidth() {
  useFullWidth.value = !useFullWidth.value
}

const actionOptions = computed(() => [
  {
    label: useFullWidth.value
      ? t('shared.formWidth')
      : t('shared.fullWidth'),
    icon: useFullWidth.value ? 'lucide-minimize-2' : 'lucide-maximize-2',
    onClick: toggleWidth,
  },
  { label: t('shared.cancel'), icon: 'lucide-x', onClick: onCancel },
])
</script>

<template>
  <AppPageHeader
    :title="
      isEdit
        ? t('settings.fiscalPeriods.editTitle')
        : t('settings.fiscalPeriods.newTitle')
    "
    :parent="{ label: t('nav.fiscalPeriods'), route: { name: 'FiscalPeriods' } }"
  >
    <template #leading>
      <StatusPill :status="statusLabel" :theme="statusTheme" />
    </template>
    <template #actions>
      <Dropdown :options="actionOptions" align="end">
        <template #trigger>
          <Button
            variant="subtle"
            theme="gray"
            icon="lucide-ellipsis"
            :label="t('shared.actions')"
            :tooltip="t('tooltip.actions')"
          />
        </template>
      </Dropdown>
      <Button
        variant="solid"
        theme="gray"
        :label="
          isEdit
            ? t('settings.fiscalPeriods.save')
            : t('settings.fiscalPeriods.create')
        "
        :loading="saving"
        :disabled="!canSubmit"
        @click="submit"
      />
    </template>
    <template #suffix>
      <Dropdown :options="actionOptions" align="end">
        <template #trigger>
          <Button
            variant="ghost"
            theme="gray"
            icon="lucide-ellipsis"
            :label="t('shared.actions')"
            :tooltip="t('tooltip.actions')"
          />
        </template>
      </Dropdown>
      <Button
        variant="ghost"
        icon="lucide-check"
        :label="
          isEdit
            ? t('settings.fiscalPeriods.save')
            : t('settings.fiscalPeriods.create')
        "
        :tooltip="
          isEdit
            ? t('settings.fiscalPeriods.save')
            : t('settings.fiscalPeriods.create')
        "
        :loading="saving"
        :disabled="!canSubmit"
        @click="submit"
      />
    </template>
  </AppPageHeader>

  <div v-if="!gateReady" class="flex justify-center py-10">
    <Spinner />
  </div>
  <div v-else :class="containerClass">
    <StatusPill class="mb-3 mt-4 sm:hidden" :status="statusLabel" :theme="statusTheme" />
    <ErrorMessage v-if="store.fiscalError" :message="store.fiscalError" class="mt-4" />

    <div class="divide-y divide-outline-gray-1">
      <FormSection>
        <FieldTooltip :text="t('settings.fiscalPeriods.nameDesc')">
          <FormControl size="md"
            v-model="form.name"
            :placeholder="t('settings.fiscalPeriods.namePlaceholder')"
            required
          >
            <template #label="{ required }">
              <FieldLabel
                :label="t('settings.fiscalPeriods.name')"
                :required="required"
              />
            </template>
          </FormControl>
        </FieldTooltip>
        <FieldTooltip :text="t('settings.fiscalPeriods.startDateDesc')">
          <div class="space-y-1.5">
            <FormLabel
              :label="t('settings.fiscalPeriods.startDate')"
              required
            />
            <DatePicker size="md"
              v-model="form.startDate"
              :format="datePickerFormat"
              required
            />
          </div>
        </FieldTooltip>
        <FieldTooltip :text="t('settings.fiscalPeriods.endDateDesc')">
          <div class="space-y-1.5">
            <FormLabel
              :label="t('settings.fiscalPeriods.endDate')"
              required
            />
            <DatePicker size="md"
              v-model="form.endDate"
              :format="datePickerFormat"
              required
            />
          </div>
        </FieldTooltip>
      </FormSection>
    </div>
  </div>
</template>
