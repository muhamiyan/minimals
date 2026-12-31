<script setup lang="ts">
import { useI18n } from 'vue-i18n'
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  Button,
  Dropdown,
  ErrorMessage,
  ScrollArea,
  Spinner,
  Tree,
  dialog,
  toast,
} from 'frappe-ui'
import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import type { TreeExposed, TreeKey, TreeNode } from 'frappe-ui'

import { useCoaStore, type Account } from '../store'
import { formatMoney } from '@/shared/format'

const { t } = useI18n()
const store = useCoaStore()
const router = useRouter()

const expanded = ref<TreeKey[]>([])
const treeRef = ref<TreeExposed | null>(null)
const gateReady = ref(false)

const treeNodes = computed<TreeNode[]>(
  () => store.tree as unknown as TreeNode[],
)

const empty = computed(() => store.tree.length === 0)

function collectGroupIds(nodes: Account[], ids: string[]): string[] {
  for (const node of nodes) {
    if ((node.children?.length ?? 0) > 0) {
      ids.push(node.id)
      collectGroupIds(node.children, ids)
    }
  }
  return ids
}

const groupIds = computed(() =>
  collectGroupIds(treeNodes.value as unknown as Account[], []),
)
const hasGroups = computed(() => groupIds.value.length > 0)
const isAllExpanded = computed(
  () =>
    hasGroups.value &&
    groupIds.value.every((id) => expanded.value.includes(id)),
)
const isAllCollapsed = computed(
  () =>
    hasGroups.value &&
    !expanded.value.some((key) => groupIds.value.includes(String(key))),
)

function expandAll() {
  treeRef.value?.expandAll()
}

function collapseAll() {
  treeRef.value?.collapseAll()
}

function asAccount(node: TreeNode): Account {
  return node as unknown as Account
}

const rootAccountIcons: Record<string, string> = {
  ASSET: 'lucide-landmark',
  LIABILITY: 'lucide-hand-coins',
  EQUITY: 'lucide-gem',
  REVENUE: 'lucide-coins',
  EXPENSE: 'lucide-receipt',
}

function accountIcon(account: Account): string {
  if (!account.parentId) {
    return rootAccountIcons[account.accountType] ?? 'lucide-folder'
  }
  return account.isHeader ? 'lucide-folder' : 'lucide-circle'
}

function findAccountById(
  nodes: Account[],
  id: string | undefined,
): Account | undefined {
  if (!id) return undefined
  for (const node of nodes) {
    if (node.id === id) return node
    const found = findAccountById(node.children ?? [], id)
    if (found) return found
  }
  return undefined
}

function accountForItem(item: HTMLElement): Account | undefined {
  const label = item.querySelector<HTMLElement>(
    ':scope > [data-slot="row"] [data-account-id]',
  )
  return findAccountById(store.tree, label?.dataset.accountId)
}

function openLeaf(account: Account | undefined) {
  if (account && (account.children?.length ?? 0) === 0) goEdit(account)
}

function onTreeClick(event: MouseEvent) {
  const target = event.target as HTMLElement
  if (target.closest('button')) return
  const item = target.closest<HTMLElement>('[role="treeitem"]')
  if (!item) return
  openLeaf(accountForItem(item))
}

function onTreeKeydown(event: KeyboardEvent) {
  if (event.key !== 'Enter' && event.key !== ' ') return
  const target = event.target as HTMLElement
  if (target.getAttribute('role') !== 'treeitem') return
  openLeaf(accountForItem(target))
}

function goCreate() {
  router.push({ name: 'AccountNew' })
}

function goDefaultAccounts() {
  router.push({
    name: 'ImportWizard',
    query: { type: 'accounts', preset: 'default' },
  })
}

function goEdit(account: Account) {
  router.push({ name: 'AccountEdit', params: { id: account.id } })
}

function goNewChild(account: Account) {
  router.push({ name: 'AccountNew', query: { parentId: account.id } })
}

function goSetup() {
  router.push({ name: 'GetStarted' })
}

function onDelete(account: Account) {
  dialog.danger({
    title: t('coa.delete'),
    message: t('coa.confirmDelete', { account: `${account.accountCode} — ${account.name}` }),
    onConfirm: async () => {
      const ok = await store.deleteAccount(account.id)
      if (!ok) throw new Error(store.error || t('coa.errors.deleteAccount'))
      toast.success(t('coa.deleted'))
      await store.fetchTree()
    },
  })
}

function rowActions(account: Account) {
  return [
    {
      label: t('coa.edit'),
      icon: 'lucide-pencil',
      onClick: () => goEdit(account),
    },
    ...(!account.isHeader
      ? [
          {
            label: t('coa.generalLedger'),
            icon: 'lucide-book-open',
            onClick: () =>
              router.push({
                name: 'AccountGl',
                params: { accountId: account.id },
              }),
          },
        ]
      : []),
    ...(account.isHeader
      ? [
          {
            label: t('coa.newChild'),
            icon: 'lucide-plus',
            onClick: () => goNewChild(account),
          },
        ]
      : []),
    {
      label: t('coa.delete'),
      icon: 'lucide-trash-2',
      theme: 'red' as const,
      onClick: () => onDelete(account),
    },
  ]
}

onMounted(async () => {
  try {
    await Promise.all([store.fetchTree(), store.fetchDefaultStatus()])
  } finally {
    gateReady.value = true
  }
})
</script>

<template>
  <AppPageHeader>
    <template #actions>
      <Button
        v-if="hasGroups && !isAllExpanded"
        variant="subtle"
        theme="gray"
        icon-left="lucide-unfold-vertical"
        :label="t('coa.expandAll')"
        @click="expandAll"
      />
      <Button
        v-if="hasGroups && !isAllCollapsed"
        variant="subtle"
        theme="gray"
        icon-left="lucide-fold-vertical"
        :label="t('coa.collapseAll')"
        @click="collapseAll"
      />
      <Button
        v-if="!store.defaultApplied"
        variant="subtle"
        theme="gray"
        icon-left="lucide-wand-sparkles"
        :label="t('coa.applyDefault')"
        :tooltip="
          store.defaultStatus === false
            ? t('coa.applyDefaultDisabled')
            : t('tooltip.applyDefaultAccounts')
        "
        :disabled="store.defaultStatus === false"
        @click="goDefaultAccounts"
      />
      <Button
        variant="solid"
        icon-left="lucide-plus"
        :label="t('coa.new')"
        @click="goCreate"
      />
    </template>
    <template #suffix>
      <div class="flex items-center gap-2">
        <Button
          v-if="!store.defaultApplied"
          variant="ghost"
          icon="lucide-wand-sparkles"
          :label="t('coa.applyDefault')"
          :tooltip="
            store.defaultStatus === false
              ? t('coa.applyDefaultDisabled')
              : t('tooltip.applyDefaultAccounts')
          "
          :disabled="store.defaultStatus === false"
          @click="goDefaultAccounts"
        />
        <Button
          variant="ghost"
          icon="lucide-plus"
          :label="t('coa.new')"
          @click="goCreate"
        />
      </div>
    </template>
  </AppPageHeader>

  <div v-if="!gateReady" class="flex justify-center py-10">
    <Spinner />
  </div>
  <div v-else class="mx-auto w-full max-w-6xl space-y-4 px-5 py-6">
    <div v-if="store.loading" class="flex justify-center py-10">
      <Spinner />
    </div>


    <div
      v-else-if="empty"
      data-tour="accounts-list"
      class="flex flex-col items-center gap-2 py-10 text-center"
    >
      <span class="lucide-landmark size-8 text-ink-gray-4" aria-hidden="true" />
      <p class="text-p-sm text-ink-gray-5">
        {{ t('coa.empty') }}
      </p>
      <div class="flex flex-wrap items-center justify-center gap-2">
        <Button
          variant="outline"
          icon-left="lucide-settings"
          :label="t('workspaceSetup.title')"
          @click="goSetup"
        />
        <Button
          variant="outline"
          theme="gray"
          icon-left="lucide-plus"
          :label="t('coa.new')"
          @click="goCreate"
        />
      </div>
    </div>

    <ScrollArea
      v-else
      orientation="both"
      class="-mx-5 w-[calc(100%+2.5rem)]"
      viewport-class="px-5 pb-1"
    >
      <Tree
        ref="treeRef"
        data-tour="accounts-list"
        class="w-max min-w-full"
        :nodes="treeNodes"
        node-key="id"
        v-model:expanded="expanded"
        @click="onTreeClick"
        @keydown="onTreeKeydown"
      >
        <template #item-prefix="{ node }">
          <span
            class="size-4 shrink-0"
            :class="accountIcon(asAccount(node))"
            aria-hidden="true"
          />
        </template>

        <template #item-label="{ node }">
          <span
            class="flex flex-1 cursor-pointer items-center gap-2 self-stretch"
            :data-account-id="node.id"
          >
            <code
              class="shrink-0 text-p-xs"
              :class="node.isHeader ? 'text-ink-gray-8' : 'text-ink-gray-5'"
            >
              {{ node.accountCode }}
            </code>
            <span
              class="whitespace-nowrap text-base"
              :class="node.active ? 'text-ink-gray-8' : 'text-ink-gray-5'"
            >
              {{ node.name }}
            </span>
          </span>
        </template>

        <template #item-suffix="{ node }">
          <div class="flex shrink-0 items-center gap-3">
            <div
              class="flex shrink-0 items-center opacity-100 transition-opacity sm:opacity-0 sm:focus-within:opacity-100 sm:group-hover/row:opacity-100"
            >
              <Dropdown
                :options="rowActions(asAccount(node))"
                :align="'end'"
              >
                <Button
                  variant="ghost"
                  theme="gray"
                  size="xs"
                  icon="lucide-more-horizontal"
                  :label="t('coa.actions')"
                />
              </Dropdown>
            </div>
            <span
              class="w-auto shrink-0 whitespace-nowrap text-right tabular-nums text-p-sm text-ink-gray-8 sm:w-40"
            >
              {{ formatMoney(asAccount(node).balance) }}
              {{
                asAccount(node).normalBalance === 'CREDIT' ? 'Cr.' : 'Dr.'
              }}
            </span>
          </div>
        </template>
      </Tree>
    </ScrollArea>

    <ErrorMessage v-if="store.error" :message="store.error" />
  </div>
</template>
