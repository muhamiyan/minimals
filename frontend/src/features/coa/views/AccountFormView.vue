<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Button,
  Checkbox,
  Combobox,
  Dropdown,
  ErrorMessage,
  FormControl,
  Select,
  Spinner,
  Switch,
  dialog,
  toast,
} from 'frappe-ui'
import FieldLabel from '@/shared/components/FieldLabel.vue'
import FieldTooltip from '@/shared/components/FieldTooltip.vue'
import StatusPill from '@/shared/components/StatusPill.vue'
import AppPageHeader from '@/shared/shell/AppPageHeader.vue'

import { useCoaStore, type Account } from '../store'

const { t } = useI18n()
const store = useCoaStore()
const route = useRoute()
const router = useRouter()

const editingId = computed(() =>
  route.name === 'AccountEdit' ? String(route.params.id) : null,
)
const isEdit = computed(() => editingId.value !== null)
const gateReady = ref(false)
const saving = ref(false)
const useFullWidth = ref(false)
const containerClass = computed(() =>
  useFullWidth.value
    ? 'mx-auto w-full px-5 pb-6 pt-0 sm:py-6'
    : 'mx-auto w-full max-w-3xl px-5 pb-6 pt-0 sm:py-6',
)

const accountTypes = computed(() => [
  { label: t('coa.type.asset'), value: 'ASSET' },
  { label: t('coa.type.liability'), value: 'LIABILITY' },
  { label: t('coa.type.equity'), value: 'EQUITY' },
  { label: t('coa.type.revenue'), value: 'REVENUE' },
  { label: t('coa.type.expense'), value: 'EXPENSE' },
])
const normalBalances = computed(() => [
  { label: t('coa.normal.debit'), value: 'DEBIT' },
  { label: t('coa.normal.credit'), value: 'CREDIT' },
])

function flatten(nodes: Account[]): Account[] {
  const rows: Account[] = []
  for (const node of nodes) {
    rows.push(node)
    rows.push(...flatten(node.children ?? []))
  }
  return rows
}

function descendantIds(id: string): Set<string> {
  const ids = new Set<string>([id])
  const walk = (nodes: Account[]) => {
    for (const node of nodes) {
      ids.add(node.id)
      walk(node.children ?? [])
    }
  }
  const find = (nodes: Account[]): Account | null => {
    for (const node of nodes) {
      if (node.id === id) return node
      const found = find(node.children ?? [])
      if (found) return found
    }
    return null
  }
  const target = find(store.tree)
  if (target) walk(target.children ?? [])
  return ids
}

const parentOptions = computed(() => {
  const excluded = editingId.value
    ? descendantIds(editingId.value)
    : new Set<string>()
  return flatten(store.tree)
    .filter((a) => !excluded.has(a.id))
    .map((a) => ({
      label: `${a.accountCode} — ${a.name}`,
      value: a.id,
    }))
})

const form = ref({
  accountCode: '',
  name: '',
  accountType: 'ASSET',
  normalBalance: 'DEBIT',
  parentId: null as string | null,
  isHeader: false,
  isPermanent: false,
  active: true,
})

const codeValid = computed(() => /^\d+(\.\d+)*$/.test(form.value.accountCode.trim()))
const canSave = computed(
  () =>
    form.value.accountCode.trim() !== '' &&
    codeValid.value &&
    form.value.name.trim() !== '' &&
    form.value.accountType !== '' &&
    form.value.normalBalance !== '',
)

function fillFromAccount(account: Account) {
  form.value = {
    accountCode: account.accountCode,
    name: account.name,
    accountType: account.accountType,
    normalBalance: account.normalBalance,
    parentId: account.parentId,
    isHeader: account.isHeader,
    isPermanent: account.isPermanent,
    active: account.active,
  }
}

async function applyNextChildCode(parentId: string) {
  const parent = flatten(store.tree).find((a) => a.id === parentId)
  const code = await store.fetchNextAccountCode(parentId)
  form.value.accountCode = code ?? (parent ? `${parent.accountCode}.` : '')
}

watch(
  () => form.value.parentId,
  (parentId, previous) => {
    if (isEdit.value || !gateReady.value) return
    if (parentId && parentId !== previous) void applyNextChildCode(parentId)
  },
)

onMounted(async () => {
  try {
    const treeLoaded = await store.fetchTree()
    if (isEdit.value && editingId.value) {
      const account = treeLoaded
        ? flatten(store.tree).find((a) => a.id === editingId.value)
        : null
      if (account) fillFromAccount(account)
      else await router.replace({ name: 'Accounts' })
      return
    }
    const parentId = route.query.parentId
    if (typeof parentId === 'string') {
      const parent = flatten(store.tree).find((a) => a.id === parentId)
      if (parent) {
        form.value = {
          accountCode: '',
          name: '',
          accountType: parent.accountType,
          normalBalance: parent.normalBalance,
          parentId: parent.id,
          isHeader: false,
          isPermanent: parent.isPermanent,
          active: true,
        }
        await applyNextChildCode(parent.id)
      }
    }
  } finally {
    gateReady.value = true
  }
})

function onSave() {
  if (!canSave.value || saving.value) return
  dialog.confirm({
    title: t('shared.confirmSaveTitle'),
    message: t('shared.confirmSaveMessage'),
    confirmLabel: t('coa.save'),
    cancelLabel: t('shared.cancel'),
    onConfirm: async () => {
      await persist()
    },
  })
}

async function persist() {
  if (!canSave.value || saving.value) return
  saving.value = true
  const payload = {
    accountCode: form.value.accountCode.trim(),
    name: form.value.name.trim(),
    accountType: form.value.accountType,
    normalBalance: form.value.normalBalance,
    parentId: form.value.parentId,
    isHeader: form.value.isHeader,
    isPermanent: form.value.isPermanent,
    active: form.value.active,
  }
  const saved = editingId.value
    ? await store.updateAccount(editingId.value, payload)
    : await store.createAccount(payload)
  saving.value = false
  if (!saved) return
  toast.success(editingId.value ? t('coa.updated') : t('coa.created'))
  await router.push({ name: 'Accounts' })
}

function onCancel() {
  router.push({ name: 'Accounts' })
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
  { label: t('coa.cancel'), icon: 'lucide-x', onClick: onCancel },
])
</script>

<template>
  <AppPageHeader
    :title="isEdit ? t('coa.editTitle') : t('coa.newTitle')"
    :parent="{ label: t('nav.accounts'), route: { name: 'Accounts' } }"
  >
    <template #leading>
      <StatusPill
        :status="form.active ? t('coa.active') : t('coa.inactive')"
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
        :label="t('coa.save')"
        :loading="saving"
        :disabled="!canSave"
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
        theme="gray"
        icon="lucide-check"
        :label="t('coa.save')"
        :tooltip="t('coa.save')"
        :loading="saving"
        :disabled="!canSave"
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
      :status="form.active ? t('coa.active') : t('coa.inactive')"
      :theme="form.active ? 'green' : 'gray'"
    />
    <form class="space-y-4" @submit.prevent="onSave">
      <ErrorMessage v-if="store.error" :message="store.error" />
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <FieldTooltip :text="t('coa.codeDesc')">
          <FormControl size="md"
            v-model="form.accountCode"
            :placeholder="t('coa.codePlaceholder')"
            :error="form.accountCode && !codeValid ? t('coa.codeError') : ''"
            required
          >
            <template #label="{ required }">
              <FieldLabel :label="t('coa.code')" :required="required" />
            </template>
          </FormControl>
        </FieldTooltip>
        <FieldTooltip :text="t('coa.nameDesc')">
          <FormControl size="md"
            v-model="form.name"
            :placeholder="t('coa.nameDesc')"
            required
          >
            <template #label="{ required }">
              <FieldLabel :label="t('coa.name')" :required="required" />
            </template>
          </FormControl>
        </FieldTooltip>
      </div>
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <FieldTooltip :text="t('coa.typeDesc')">
          <Select size="md" v-model="form.accountType" :options="accountTypes" required>
            <template #label="{ required }">
              <FieldLabel :label="t('coa.typeLabel')" :required="required" />
            </template>
          </Select>
        </FieldTooltip>
        <FieldTooltip :text="t('coa.normalDesc')">
          <Select size="md"
            v-model="form.normalBalance"
            :options="normalBalances"
            required
          >
            <template #label="{ required }">
              <FieldLabel :label="t('coa.normalLabel')" :required="required" />
            </template>
          </Select>
        </FieldTooltip>
      </div>
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <FieldTooltip :text="t('coa.parentDesc')">
          <Combobox size="md"
            v-model="form.parentId"
            :placeholder="t('coa.parentPlaceholder')"
            :options="parentOptions"
          >
            <template #label="{ required }">
              <FieldLabel :label="t('coa.parent')" :required="required" />
            </template>
          </Combobox>
        </FieldTooltip>
        <div
          class="flex flex-wrap items-start gap-x-4 gap-y-3 sm:contents"
        >
          <FieldTooltip :text="t('coa.isHeaderDesc')" wrapper-class="w-auto">
            <Checkbox size="md"
              v-model="form.isHeader"
              class="[&>div]:flex-col-reverse [&>div]:items-start [&>div]:gap-1"
            >
              <template #label="{ required }">
                <FieldLabel :label="t('coa.isHeader')" :required="required" />
              </template>
            </Checkbox>
          </FieldTooltip>
          <FieldTooltip :text="t('coa.isPermanentDesc')" wrapper-class="w-auto">
            <Checkbox size="md"
              v-model="form.isPermanent"
              class="[&>div]:flex-col-reverse [&>div]:items-start [&>div]:gap-1"
            >
              <template #label="{ required }">
                <FieldLabel :label="t('coa.isPermanent')" :required="required" />
              </template>
            </Checkbox>
          </FieldTooltip>
          <FieldTooltip :text="t('coa.activeDesc')" wrapper-class="w-auto">
            <Switch size="md"
              v-model="form.active"
              class="[&>div]:flex-col [&>div]:items-start [&>div]:justify-start [&>div]:gap-y-1.5"
            >
              <template #label="{ required }">
                <FieldLabel :label="t('coa.active')" :required="required" />
              </template>
            </Switch>
          </FieldTooltip>
        </div>
      </div>
    </form>
  </div>
</template>
