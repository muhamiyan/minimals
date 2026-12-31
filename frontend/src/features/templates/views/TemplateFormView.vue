<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import {
  Button,
  Dropdown,
  ErrorMessage,
  FormControl,
  Select,
  Spinner,
  Switch,
  dialog,
  toast,
} from 'frappe-ui'

import EditableGrid from '@/shared/components/EditableGrid.vue'
import FieldLabel from '@/shared/components/FieldLabel.vue'
import FieldTooltip from '@/shared/components/FieldTooltip.vue'
import FormSection from '@/shared/components/FormSection.vue'
import StatusPill from '@/shared/components/StatusPill.vue'
import type { GridColumn } from '@/shared/components/editableGrid'
import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import { useCoaStore } from '@/features/coa/store'

import { useTemplatesStore, type Template } from '../store'

const { t } = useI18n()
const templates = useTemplatesStore()
const coa = useCoaStore()
const route = useRoute()
const router = useRouter()

const editingId = computed(() =>
  route.name === 'TemplateEdit' ? String(route.params.id) : null,
)
const isEdit = computed(() => editingId.value !== null)

const categories = computed(() => [
  { label: t('templates.category.income'), value: 'INCOME' },
  { label: t('templates.category.expense'), value: 'EXPENSE' },
  { label: t('templates.category.payment'), value: 'PAYMENT' },
  { label: t('templates.category.receipt'), value: 'RECEIPT' },
  { label: t('templates.category.transfer'), value: 'TRANSFER' },
])
const cashFlowCategories = computed(() => [
  { label: t('templates.editor.optional'), value: '' },
  { label: t('templates.cashFlow.operating'), value: 'OPERATING' },
  { label: t('templates.cashFlow.investing'), value: 'INVESTING' },
  { label: t('templates.cashFlow.financing'), value: 'FINANCING' },
])
const templateTypes = computed(() => [
  { label: t('templates.type.simple'), value: 'SIMPLE' },
  { label: t('templates.type.detailed'), value: 'DETAILED' },
])
interface EditorLine {
  position: string
  formula: string
  description: string
  accountId: string | null
  accountHint: string | null
}

const saving = ref(false)
const gateReady = ref(false)
const useFullWidth = ref(false)
const containerClass = computed(() =>
  useFullWidth.value
    ? 'mx-auto w-full px-3 sm:px-5'
    : 'mx-auto w-full max-w-[940px] px-3 sm:px-5',
)
const form = ref({
  name: '',
  category: 'INCOME',
  cashFlowCategory: '',
  templateType: 'SIMPLE',
  description: '',
  active: true,
})
const lines = ref<EditorLine[]>([])
const detail = ref<Template | null>(null)

const isDetailed = computed(() => form.value.templateType === 'DETAILED')

function newLine(position = 'DEBIT'): EditorLine {
  return {
    position,
    formula: 'amount',
    description: '',
    accountId: null,
    accountHint: null,
  }
}

const gridColumns = computed<GridColumn[]>(() => {
  const columns: GridColumn[] = [
    {
      id: 'position',
      label: t('transactions.manual.position'),
      description: t('templates.editor.positionDescription'),
      type: 'select',
      options: [
        { label: t('transactions.manual.debit'), value: 'DEBIT' },
        { label: t('transactions.manual.credit'), value: 'CREDIT' },
      ],
      required: true,
    },
    {
      id: 'accountId',
      label: t('transactions.form.account'),
      description: t('templates.editor.accountDescription'),
      type: 'account',
      options: coa.accountOptions,
      required: true,
    },
  ]
  if (isDetailed.value) {
    columns.push({
      id: 'formula',
      label: t('templates.editor.formula'),
      description: t('templates.editor.formulaDescription'),
      type: 'text',
      required: true,
    })
  }
  columns.push(
    {
      id: 'description',
      label: t('templates.editor.lineDescription'),
      description: t('templates.editor.lineDescriptionHint'),
      type: 'text',
    },
    {
      id: '_action',
      label: '',
      type: 'action',
    },
  )
  return columns
})

onMounted(async () => {
  try {
    await coa.fetchAccounts()
    if (isEdit.value && editingId.value) {
      detail.value = await templates.getTemplate(editingId.value)
      if (!detail.value) {
        await router.replace({ name: 'Templates' })
        return
      }
      if (detail.value.isSystem) {
        toast.warning(t('templates.list.systemCannotEdit'))
        await router.replace({ name: 'Templates' })
        return
      }
      form.value = {
        name: detail.value.name,
        category: detail.value.category,
        cashFlowCategory: detail.value.cashFlowCategory ?? '',
        templateType: detail.value.templateType,
        description: detail.value.description ?? '',
        active: detail.value.active,
      }
      lines.value = detail.value.lines.map((line) => ({
        position: line.position,
        formula: line.formula || 'amount',
        description: line.description ?? '',
        accountId: line.accountId,
        accountHint: line.accountHint,
      }))
    } else {
      lines.value = [newLine('DEBIT'), newLine('CREDIT')]
    }
  } finally {
    gateReady.value = true
  }
})

function missingRequiredLabels(): string[] {
  const missing: string[] = []
  if (!form.value.name.trim()) missing.push(t('templates.editor.name'))
  if (!form.value.category) missing.push(t('templates.editor.category'))
  if (!lines.value.length) missing.push(t('transactions.manual.lines'))
  return missing
}

function linesMissingAccount(): number[] {
  return lines.value
    .map((line, index) => ({ line, index }))
    .filter(({ line }) => line.accountId === null && line.accountHint === null)
    .map(({ index }) => index + 1)
}

function addLine() {
  lines.value.push(newLine())
}

function removeLine(index: number) {
  if (lines.value.length <= 2) return
  lines.value.splice(index, 1)
}

async function persistTemplate() {
  if (saving.value) return
  saving.value = true
  try {
    const payload = {
      name: form.value.name.trim(),
      category: form.value.category,
      cashFlowCategory: form.value.cashFlowCategory || null,
      templateType: form.value.templateType,
      description: form.value.description.trim() || null,
      active: form.value.active,
      lines: lines.value.map((line, index) => ({
        lineOrder: index + 1,
        position: line.position,
        formula: isDetailed.value
          ? line.formula.trim() || 'amount'
          : 'amount',
        description: line.description.trim() || null,
        accountId: line.accountId,
        accountHint: line.accountHint,
      })),
    }
    const saved = editingId.value
      ? await templates.updateTemplate(editingId.value, payload)
      : await templates.createTemplate(payload)
    if (!saved) {
      throw new Error(
        templates.error || t('templates.errors.saveTemplate'),
      )
    }
    toast.success(
      editingId.value
        ? t('templates.editor.updatedSuccess')
        : t('templates.editor.createdSuccess'),
    )
    await router.push({ name: 'Templates' })
  } finally {
    saving.value = false
  }
}

async function onSave() {
  if (saving.value) return
  const missing = missingRequiredLabels()
  if (missing.length) {
    dialog.confirm({
      title: t('templates.editor.incompleteTitle'),
      message: t('templates.editor.incompleteMessage', {
        fields: missing.join(', '),
      }),
      theme: 'amber',
      actions: [
        {
          label: t('shared.ok'),
          variant: 'solid',
          theme: 'gray',
          onClick: ({ close }) => close(),
        },
      ],
    })
    return
  }
  const linesWithoutAccount = linesMissingAccount()
  if (linesWithoutAccount.length) {
    dialog.confirm({
      title: t('templates.editor.missingAccountTitle'),
      message: t('templates.editor.missingAccountMessage', {
        lines: linesWithoutAccount.join(', '),
      }),
      theme: 'amber',
      confirmLabel: t('templates.editor.saveAnyway'),
      cancelLabel: t('shared.cancel'),
      onConfirm: async () => {
        await persistTemplate()
      },
    })
    return
  }
  dialog.confirm({
    title: t('shared.confirmSaveTitle'),
    message: t('shared.confirmSaveMessage'),
    confirmLabel: t('templates.editor.save'),
    cancelLabel: t('shared.cancel'),
    onConfirm: async () => {
      try {
        await persistTemplate()
      } catch (e: any) {
        toast.error(e?.message || t('templates.errors.saveTemplate'))
      }
    },
  })
}

function onDelete() {
  const name = detail.value?.name ?? ''
  dialog.danger({
    title: t('templates.editor.deleteTitle'),
    message: t('templates.editor.deleteMessage', { name }),
    onConfirm: async () => {
      if (!editingId.value) return
      const ok = await templates.deleteTemplate(editingId.value)
      if (!ok) throw new Error(templates.error || t('templates.errors.deleteTemplate'))
      toast.success(t('templates.editor.deletedSuccess'))
      await router.push({ name: 'Templates' })
    },
  })
}

function onCancel() {
  router.push({ name: 'Templates' })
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
  ...(isEdit.value
    ? [
        {
          label: t('templates.editor.delete'),
          icon: 'lucide-trash-2',
          theme: 'red' as const,
          onClick: onDelete,
        },
      ]
    : []),
])
</script>

<template>
  <AppPageHeader
    :title="
      isEdit
        ? t('templates.editor.editTitle')
        : t('templates.editor.createTitle')
    "
    :parent="{ label: t('nav.templates'), route: { name: 'Templates' } }"
  >
    <template #leading>
      <StatusPill
        :status="form.active ? t('templates.editor.active') : t('templates.editor.inactive')"
        :theme="form.active ? 'green' : 'gray'"
      />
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
        :label="t('templates.editor.save')"
        :loading="saving"
        :disabled="saving"
        @click="onSave"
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
        :label="t('templates.editor.save')"
        :tooltip="t('templates.editor.save')"
        :loading="saving"
        :disabled="saving"
        @click="onSave"
      />
    </template>
  </AppPageHeader>

  <div v-if="!gateReady" class="flex justify-center py-10">
    <Spinner />
  </div>
  <div v-else :class="containerClass">
    <StatusPill
      class="mb-3 mt-4 sm:hidden"
      :status="form.active ? t('templates.editor.active') : t('templates.editor.inactive')"
      :theme="form.active ? 'green' : 'gray'"
    />
    <ErrorMessage v-if="templates.error" :message="templates.error" class="mt-4" />

    <div class="divide-y divide-outline-gray-1">
      <FormSection>
        <FieldTooltip :text="t('templates.editor.nameDescription')">
          <FormControl size="md"
            v-model="form.name"
            placeholder="Pembelian Persediaan"
            required
          >
            <template #label="{ required }">
              <FieldLabel
                :label="t('templates.editor.name')"
                :required="required"
              />
            </template>
          </FormControl>
        </FieldTooltip>
        <FieldTooltip :text="t('templates.editor.categoryDescription')">
          <Select size="md" v-model="form.category" :options="categories" required>
            <template #label="{ required }">
              <FieldLabel
                :label="t('templates.editor.category')"
                :required="required"
              />
            </template>
          </Select>
        </FieldTooltip>
        <FieldTooltip :text="t('templates.editor.templateTypeDescription')">
          <Select size="md" v-model="form.templateType" :options="templateTypes" required>
            <template #label="{ required }">
              <FieldLabel
                :label="t('templates.editor.templateType')"
                :required="required"
              />
            </template>
          </Select>
        </FieldTooltip>
        <FieldTooltip :text="t('templates.editor.cashFlowDescription')">
          <Select size="md"
            v-model="form.cashFlowCategory"
            :placeholder="t('templates.editor.optional')"
            :options="cashFlowCategories"
          >
            <template #label="{ required }">
              <FieldLabel
                :label="t('templates.editor.cashFlowCategory')"
                :required="required"
              />
            </template>
          </Select>
        </FieldTooltip>
        <FieldTooltip :text="t('templates.editor.descriptionDescription')">
          <FormControl size="md"
            v-model="form.description"
            placeholder="Pembelian persediaan"
          >
            <template #label="{ required }">
              <FieldLabel
                :label="t('transactions.form.description')"
                :required="required"
              />
            </template>
          </FormControl>
        </FieldTooltip>
        <FieldTooltip :text="t('templates.editor.activeDescription')">
          <Switch size="md"
            v-model="form.active"
            class="[&>div]:flex-col [&>div]:items-start [&>div]:justify-start [&>div]:gap-y-1.5"
          >
            <template #label="{ required }">
              <FieldLabel
                :label="t('templates.editor.active')"
                :required="required"
              />
            </template>
          </Switch>
        </FieldTooltip>
      </FormSection>

      <FormSection
        :title="t('transactions.manual.lines')"
        :title-tooltip="t('templates.editor.linesDescription')"
      >
        <EditableGrid
          class="md:col-span-2 w-full"
          :label="t('templates.editor.linesLabel')"
          required
          :columns="gridColumns"
          :rows="lines"
          :min-rows="2"
          :add-label="t('transactions.manual.addLine')"
          :remove-label="t('transactions.manual.removeLine')"
          @add-row="addLine"
          @remove-row="removeLine"
        />
      </FormSection>

    </div>
  </div>
</template>
