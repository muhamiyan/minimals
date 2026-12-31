<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  Button,
  ErrorMessage,
  FormControl,
  Select,
  Spinner,
  Switch,
  Textarea,
  dialog,
  toast,
} from 'frappe-ui'
import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import FieldLabel from '@/shared/components/FieldLabel.vue'
import FieldTooltip from '@/shared/components/FieldTooltip.vue'
import FormSection from '@/shared/components/FormSection.vue'
import { DATE_FORMATS, dateFormatPreview } from '@/shared/format'

import { useSettingsStore } from '../store'
import { BIDANG_USAHA_OPTIONS } from '../bidangUsaha'

const settings = useSettingsStore()
const gateReady = ref(false)
const { t } = useI18n()

const industryOptions = computed(() =>
  BIDANG_USAHA_OPTIONS.map((option) => ({
    label: t(option.labelKey),
    value: option.value,
  })),
)

const dateFormatOptions = computed(() =>
  DATE_FORMATS.map((pattern) => ({
    label: dateFormatPreview(pattern),
    value: pattern,
  })),
)

const currencies = ['IDR', 'USD', 'SGD', 'MYR', 'EUR', 'GBP', 'JPY', 'AUD'].map(
  (code) => ({ label: code, value: code }),
)

const fractionDigitsOptions = [0, 1, 2].map((value) => ({
  label: String(value),
  value,
}))

const roundingModes = [
  'HALF_UP',
  'HALF_EVEN',
  'HALF_DOWN',
  'DOWN',
  'UP',
  'FLOOR',
  'CEILING',
].map((code) => ({ label: code, value: code }))

const form = ref({
  companyName: '',
  address: '',
  phone: '',
  email: '',
  fiscalYearRequired: false,
  currencyCode: 'IDR',
  moneyFractionDigits: 2,
  roundingMode: 'HALF_UP',
  dateFormat: 'dd-mm-yyyy',
  industry: null as string | null,
})

const canSave = computed(
  () => configLoaded.value && form.value.companyName.trim() !== '',
)
const saving = ref(false)
const configLoaded = ref(false)

function populate() {
  const config = settings.config
  const industry = config?.industry ?? null
  form.value = {
    companyName: config?.companyName ?? '',
    address: config?.address ?? '',
    phone: config?.phone ?? '',
    email: config?.email ?? '',
    fiscalYearRequired: config?.fiscalYearRequired ?? false,
    currencyCode: config?.currencyCode ?? 'IDR',
    moneyFractionDigits: config?.moneyFractionDigits ?? 2,
    roundingMode: config?.roundingMode ?? 'HALF_UP',
    dateFormat: config?.dateFormat ?? 'dd-mm-yyyy',
    industry:
      industry && BIDANG_USAHA_OPTIONS.some((o) => o.value === industry)
        ? industry
        : null,
  }
}

function onSave() {
  if (!canSave.value || saving.value) return
  dialog.confirm({
    title: t('shared.confirmSaveTitle'),
    message: t('shared.confirmSaveMessage'),
    confirmLabel: t('settings.company.save'),
    cancelLabel: t('shared.cancel'),
    onConfirm: async () => {
      await persist()
    },
  })
}

async function persist() {
  if (!canSave.value || saving.value) return
  saving.value = true
  const saved = await settings.updateConfig({
    companyName: form.value.companyName.trim(),
    address: form.value.address.trim() || null,
    phone: form.value.phone.trim() || null,
    email: form.value.email.trim() || null,
    fiscalYearRequired: form.value.fiscalYearRequired,
    currencyCode: form.value.currencyCode,
    moneyFractionDigits: form.value.moneyFractionDigits,
    roundingMode: form.value.roundingMode,
    dateFormat: form.value.dateFormat,
    industry: form.value.industry,
  })
  saving.value = false
  if (saved) toast.success(t('settings.company.saved'))
}

onMounted(async () => {
  try {
    const loaded = await settings.fetchConfig()
    if (loaded) {
      populate()
      configLoaded.value = true
    }
  } finally {
    gateReady.value = true
  }
})
</script>

<template>
  <AppPageHeader>
    <template #actions>
      <Button
        variant="solid"
        icon-left="lucide-save"
        :label="t('settings.company.save')"
        data-tour="company-save"
        :loading="saving"
        :disabled="!canSave"
        @click="onSave"
      />
    </template>
    <template #suffix>
      <Button
        variant="ghost"
        icon="lucide-save"
        :label="t('settings.company.save')"
        :tooltip="t('settings.company.save')"
        :loading="saving"
        :disabled="!canSave"
        @click="onSave"
      />
    </template>
  </AppPageHeader>

  <div v-if="!gateReady" class="flex justify-center py-10">
    <Spinner />
  </div>
  <div v-else class="mx-auto w-full max-w-[940px] px-3 sm:px-5">
    <div v-if="settings.loading" class="flex justify-center py-10">
      <Spinner />
    </div>

    <template v-else>
      <div class="divide-y divide-outline-gray-1">
        <FormSection data-tour="company-identity">
              <FieldTooltip :text="t('settings.company.companyNameDesc')">
                <FormControl size="md"
                  v-model="form.companyName"
                  placeholder="PT Contoh Indonesia"
                  required
                >
                  <template #label="{ required }">
                    <FieldLabel
                      :label="t('settings.company.companyName')"
                      :required="required"
                    />
                  </template>
                </FormControl>
              </FieldTooltip>
              <FieldTooltip :text="t('settings.company.industryDesc')">
                <Select size="md"
                  v-model="form.industry"
                  data-tour="bidang-usaha"
                  :placeholder="t('settings.company.industryPlaceholder')"
                  :options="industryOptions"
                >
                  <template #label="{ required }">
                    <FieldLabel
                      :label="t('settings.company.industry')"
                      :required="required"
                    />
                  </template>
                </Select>
              </FieldTooltip>
              <FieldTooltip
                :text="t('settings.company.addressDesc')"
                wrapper-class="w-full min-w-0 md:col-span-2"
              >
                <Textarea size="md"
                  v-model="form.address"
                  placeholder="Jl. Contoh No. 1, Jakarta"
                >
                  <template #label="{ required }">
                    <FieldLabel
                      :label="t('settings.company.address')"
                      :required="required"
                    />
                  </template>
                </Textarea>
              </FieldTooltip>
              <FieldTooltip :text="t('settings.company.phoneDesc')">
                <FormControl size="md" v-model="form.phone" placeholder="021-123456">
                  <template #label="{ required }">
                    <FieldLabel
                      :label="t('settings.company.phone')"
                      :required="required"
                    />
                  </template>
                </FormControl>
              </FieldTooltip>
              <FieldTooltip :text="t('settings.company.emailDesc')">
                <FormControl size="md"
                  v-model="form.email"
                  type="email"
                  placeholder="keuangan@contoh.id"
                >
                  <template #label="{ required }">
                    <FieldLabel
                      :label="t('settings.company.email')"
                      :required="required"
                    />
                  </template>
                </FormControl>
              </FieldTooltip>
            </FormSection>
            <FormSection :title="t('settings.company.system')">
              <FieldTooltip :text="t('settings.company.dateFormatDesc')">
                <Select size="md"
                  v-model="form.dateFormat"
                  :options="dateFormatOptions"
                  required
                >
                  <template #label="{ required }">
                    <FieldLabel
                      :label="t('settings.company.dateFormat')"
                      :required="required"
                    />
                  </template>
                </Select>
              </FieldTooltip>
              <FieldTooltip :text="t('settings.company.fiscalYearRequiredDesc')">
                <Switch size="md" v-model="form.fiscalYearRequired">
                  <template #label="{ required }">
                    <FieldLabel
                      :label="t('settings.company.fiscalYearRequired')"
                      :required="required"
                    />
                  </template>
                </Switch>
              </FieldTooltip>
              <FieldTooltip :text="t('settings.company.currencyDesc')">
                <Select size="md"
                  v-model="form.currencyCode"
                  :options="currencies"
                  required
                >
                  <template #label="{ required }">
                    <FieldLabel
                      :label="t('settings.company.currency')"
                      :required="required"
                    />
                  </template>
                </Select>
              </FieldTooltip>
              <FieldTooltip :text="t('settings.company.moneyFractionDigitsDesc')">
                <Select size="md"
                  v-model="form.moneyFractionDigits"
                  :options="fractionDigitsOptions"
                  required
                >
                  <template #label="{ required }">
                    <FieldLabel
                      :label="t('settings.company.moneyFractionDigits')"
                      :required="required"
                    />
                  </template>
                </Select>
              </FieldTooltip>
              <FieldTooltip :text="t('settings.company.roundingModeDesc')">
                <Select size="md"
                  v-model="form.roundingMode"
                  :options="roundingModes"
                  required
                >
                  <template #label="{ required }">
                    <FieldLabel
                      :label="t('settings.company.roundingMode')"
                      :required="required"
                    />
                  </template>
                </Select>
              </FieldTooltip>
            </FormSection>
      </div>

      <ErrorMessage v-if="settings.error" :message="settings.error" class="mt-4" />
    </template>
  </div>
</template>
