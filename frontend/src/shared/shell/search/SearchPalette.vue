<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  Badge,
  Button,
  KeyboardShortcut,
  KeyboardShortcutsDialog,
  ScrollArea,
  TabButtons,
} from 'frappe-ui'
import {
  CommandPalette,
  CommandPaletteEmpty,
  CommandPaletteFooter,
  CommandPaletteInput,
  CommandPaletteItem,
  CommandPaletteList,
  type CommandPaletteValue,
} from 'frappe-ui/experimental'

import { scoreKeys } from './fuzzy'
import { useShellSearchProvider } from './provider'
import type { SearchEntry } from './types'

const open = defineModel<boolean>('open', { default: false })
const { t } = useI18n()
const provider = useShellSearchProvider()

const entries = computed(() => provider?.entries.value ?? [])
const loading = computed(() => provider?.loading?.value ?? false)

const query = ref('')
const disabled = ref(new Set<string>())
const skipActions = ref(false)
const showMore = ref(false)
const limit = ref(50)
const helpOpen = ref(false)

const allowedLimits = [50, 100, 500, -1]
const GROUP_ORDER = ['Docs', 'List', 'Create', 'Page']

const groups = computed(() => {
  const labels = new Map<string, string>()
  for (const entry of entries.value) labels.set(entry.group, entry.groupLabel)
  return [...labels]
    .map(([value, label]) => ({ value, label }))
    .filter((group) => !(skipActions.value && group.value === 'Create'))
    .sort(
      (left, right) =>
        (GROUP_ORDER.indexOf(left.value) + 1 || GROUP_ORDER.length + 1) -
        (GROUP_ORDER.indexOf(right.value) + 1 || GROUP_ORDER.length + 1),
    )
})

const schemaFilters = computed(() => {
  const labels = new Map<string, string>()
  for (const entry of entries.value) {
    if (entry.schema) labels.set(entry.schema, entry.schemaLabel ?? entry.schema)
  }
  return [...labels].map(([value, label]) => ({ value, label }))
})

function isFilterOn(key: string): boolean {
  return !disabled.value.has(key)
}

function toggle(key: string): void {
  const next = new Set(disabled.value)
  if (next.has(key)) next.delete(key)
  else next.add(key)
  disabled.value = next
}

const results = computed<SearchEntry[]>(() => {
  const term = query.value.trim()
  return entries.value
    .filter((entry) => isFilterOn(entry.group))
    .filter((entry) => !entry.schema || isFilterOn(`schema:${entry.schema}`))
    .filter((entry) => !(skipActions.value && entry.group === 'Create'))
    .map((entry) => ({
      entry,
      score: term
        ? scoreKeys(term, [
            entry.label,
            entry.description,
            ...(entry.keywords ?? []),
          ])
        : 1,
    }))
    .filter(({ score }) => score > 0)
    .sort((left, right) => right.score - left.score)
    .map(({ entry }) => entry)
})

const suggestions = computed(() =>
  limit.value === -1 ? results.value : results.value.slice(0, limit.value),
)

const limitOptions = computed(() =>
  allowedLimits
    .filter(
      (value) =>
        value < results.value.length || value === limit.value || value === -1,
    )
    .map((value) => ({
      value,
      label: value === -1 ? t('search.all') : String(value),
    })),
)

watch(open, (isOpen) => {
  if (isOpen) {
    provider?.onOpen?.()
    return
  }
  provider?.onClose?.()
  helpOpen.value = false
  query.value = ''
})

watch(query, (value) => {
  if (open.value) provider?.onQueryChange?.(value)
})

function select(value: CommandPaletteValue): void {
  const entry = value as unknown as SearchEntry
  open.value = false
  void Promise.resolve(entry.action())
}

function onKeydown(event: KeyboardEvent): void {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault()
    open.value = !open.value
    return
  }
  if (!open.value || helpOpen.value || !(event.metaKey || event.ctrlKey)) return
  if (!/^Digit[1-9]$/.test(event.code)) return
  const group = groups.value[Number(event.code.slice(5)) - 1]
  if (group) {
    event.preventDefault()
    toggle(group.value)
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <CommandPalette
    v-model:open="open"
    v-model:query="query"
    :filterable="false"
    :title="t('menu.search')"
    @select="select"
  >
    <CommandPaletteInput :placeholder="t('search.placeholder')" />

    <CommandPaletteList class="py-2.5 scroll-py-2.5 empty:py-0">
      <CommandPaletteItem
        v-for="entry in suggestions"
        :key="entry.id"
        :value="entry"
        :label="entry.label"
      >
        <span class="flex min-w-0 items-baseline gap-2">
          <span class="truncate">{{ entry.label }}</span>
          <span
            v-if="entry.description"
            class="min-w-0 truncate text-sm text-ink-gray-5"
          >
            {{ entry.description }}
          </span>
        </span>
        <template #suffix>
          <Badge v-if="entry.badge">{{ entry.badge }}</Badge>
        </template>
      </CommandPaletteItem>
    </CommandPaletteList>

    <CommandPaletteEmpty>
      {{ loading ? t('search.searching') : t('shared.noResults') }}
    </CommandPaletteEmpty>

    <CommandPaletteFooter>
      <div class="flex w-full min-w-0 select-none flex-col gap-3 text-sm">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="flex flex-wrap gap-1.5">
            <Button
              v-for="group in groups"
              :key="group.value"
              size="xs"
              :variant="isFilterOn(group.value) ? 'subtle' : 'outline'"
              :aria-pressed="isFilterOn(group.value)"
              @click="toggle(group.value)"
            >
              {{ group.label }}
            </Button>
          </div>
          <Button
            class="ms-auto shrink-0"
            size="xs"
            variant="ghost"
            :aria-expanded="showMore"
            @click="showMore = !showMore"
          >
            {{ showMore ? t('search.fewerFilters') : t('search.moreFilters') }}
          </Button>
        </div>

        <ScrollArea v-if="showMore" viewport-class="max-h-40">
          <div class="flex flex-col gap-2">
            <div class="flex flex-wrap gap-1.5">
              <Button
                size="xs"
                :variant="skipActions ? 'subtle' : 'outline'"
                :aria-pressed="skipActions"
                @click="skipActions = !skipActions"
              >
                {{ t('search.skipActions') }}
              </Button>
            </div>
            <div v-if="schemaFilters.length" class="flex flex-wrap gap-1.5">
              <Button
                v-for="filter in schemaFilters"
                :key="filter.value"
                class="whitespace-nowrap"
                size="xs"
                :variant="
                  isFilterOn(`schema:${filter.value}`) ? 'subtle' : 'outline'
                "
                :aria-pressed="isFilterOn(`schema:${filter.value}`)"
                @click="toggle(`schema:${filter.value}`)"
              >
                {{ filter.label }}
              </Button>
            </div>
          </div>
        </ScrollArea>

        <div
          class="flex flex-wrap items-center justify-between gap-2 text-ink-gray-5"
        >
          <div class="flex flex-wrap items-center gap-x-3 gap-y-1">
            <p class="flex h-7 items-center gap-1 whitespace-nowrap">
              <KeyboardShortcut combo="ArrowUp" />
              <KeyboardShortcut combo="ArrowDown" />
              {{ t('search.navigate') }}
            </p>
            <p class="flex h-7 items-center gap-1 whitespace-nowrap">
              <KeyboardShortcut combo="Enter" /> {{ t('search.select') }}
            </p>
            <p class="flex h-7 items-center gap-1 whitespace-nowrap">
              <KeyboardShortcut combo="Escape" /> {{ t('search.close') }}
            </p>
            <Button
              size="xs"
              variant="ghost"
              icon-left="lucide-circle-help"
              @click="helpOpen = true"
            >
              {{ t('search.help') }}
            </Button>
          </div>

          <div class="ms-auto flex items-center gap-2 whitespace-nowrap">
            <p v-if="results.length">
              {{
                t('search.resultCount', {
                  shown: suggestions.length,
                  total: results.length,
                })
              }}
            </p>
            <TabButtons
              v-if="results.length > 50"
              v-model="limit"
              :aria-label="t('search.resultLimit')"
              size="sm"
              :options="limitOptions"
            />
          </div>
        </div>
      </div>
    </CommandPaletteFooter>
  </CommandPalette>

  <KeyboardShortcutsDialog
    v-model:open="helpOpen"
    :title="t('search.shortcutsTitle')"
  >
    <div class="grid gap-3 text-sm md:grid-cols-2">
      <div class="flex items-center justify-between gap-3">
        <span>{{ t('search.openSearch') }}</span>
        <KeyboardShortcut combo="Mod+K" />
      </div>
      <div class="flex items-center justify-between gap-3">
        <span>{{ t('search.navigate') }}</span>
        <span class="flex gap-1">
          <KeyboardShortcut combo="ArrowUp" />
          <KeyboardShortcut combo="ArrowDown" />
        </span>
      </div>
      <div class="flex items-center justify-between gap-3">
        <span>{{ t('search.select') }}</span>
        <KeyboardShortcut combo="Enter" />
      </div>
      <div class="flex items-center justify-between gap-3">
        <span>{{ t('search.close') }}</span>
        <KeyboardShortcut combo="Escape" />
      </div>
      <div class="flex items-center justify-between gap-3">
        <span>{{ t('search.toggleGroup') }}</span>
        <KeyboardShortcut combo="Mod+1" />
      </div>
    </div>
  </KeyboardShortcutsDialog>
</template>
