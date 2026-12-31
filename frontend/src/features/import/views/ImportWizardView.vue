<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import {
  Button,
  Checkbox,
  Dialog,
  Dropdown,
  ScrollArea,
  Select,
  Spinner,
  TextInput,
  toast,
  type DialogAction,
} from 'frappe-ui'
import {
  List,
  ListCell,
  ListHeader,
  ListHeaderCell,
  ListRow,
  ListRows,
} from 'frappe-ui/list'

import AppPageHeader from '@/shared/shell/AppPageHeader.vue'
import { api, getErrorMessage } from '@/shared/api'
import { parseCsv, toCsv } from '../csv'
import {
  IMPORT_OPTIONS,
  findImportType,
  type ImportField,
  type ImportTypeDef,
} from '../importTypes'

interface FailedRow {
  name: string
  message: string
  rows: number[]
}

const { t, te } = useI18n()
const route = useRoute()
const router = useRouter()

const fileInput = ref<HTMLInputElement | null>(null)
const selectedType = ref('')
const columns = ref<(string | null)[]>([])
const rows = ref<string[][]>([])
const fileName = ref('')
const preset = ref('')
const loadingPreset = ref(false)
const errorMessage = ref('')
const isMakingEntries = ref(false)
const complete = ref(false)
const showColumnPicker = ref(false)
const cannotOpen = ref(false)
const cannotMessage = ref('')
const success = ref<string[]>([])
const failed = ref<FailedRow[]>([])
const skipped = ref<string[]>([])

const currentType = computed<ImportTypeDef | undefined>(() =>
  findImportType(selectedType.value),
)
const hasImporter = computed(() => Boolean(currentType.value))
const isPreset = computed(() => preset.value !== '')
const fieldByKey = computed(
  () =>
    new Map(
      (currentType.value?.fields ?? []).map((field) => [field.key, field]),
    ),
)
const importTypeOptions = computed(() =>
  IMPORT_OPTIONS.map((option) => ({
    label: t(option.labelKey),
    value: option.key,
  })),
)
const selectedOption = computed(() => selectedType.value)
const seedOptions = computed(() => {
  const type = currentType.value
  if (!type) return []
  return [
    { label: t('importWizard.seedNone'), value: '' },
    ...type.presets.map((option) => ({
      label: t(option.labelKey),
      value: option.key,
    })),
  ]
})
const selectedSeed = computed(() => preset.value)
const selectedPreset = computed(() =>
  currentType.value?.presets.find((option) => option.key === preset.value),
)
const columnOptions = computed(() => [
  ...(currentType.value?.fields ?? []).map((field) => ({
    label: fieldLabel(field),
    value: field.key,
  })),
  { label: t('importWizard.none'), value: '' },
])
const gridColumns = computed(() => [
  '4rem',
  ...columns.value.map(() => '12rem'),
])
const hasRows = computed(() => rows.value.length > 0)
const canImportData = computed(() => hasImporter.value && hasRows.value)

function fieldLabel(field: ImportField): string {
  return t(field.labelKey)
}

function columnField(index: number): ImportField | undefined {
  const key = columns.value[index]
  return key ? fieldByKey.value.get(key) : undefined
}

function columnLabel(index: number): string {
  const field = columnField(index)
  return field ? fieldLabel(field) : t('importWizard.temporary')
}

function columnPlaceholder(index: number): string {
  const field = columnField(index)
  return field ? fieldLabel(field) : t('importWizard.selectColumn')
}

function isColumnRequired(index: number): boolean {
  return Boolean(columnField(index)?.required)
}

function errorText(message: string): string {
  const key = `error.${message}`
  if (te(key)) return t(key)
  return message.replace(/_/g, ' ').replace(/^./, (char) => char.toUpperCase())
}

function formatCell(value: unknown): string {
  if (value === true) return 'true'
  if (value === false) return 'false'
  if (value === null || value === undefined) return ''
  return String(value)
}

function padRow(row: string[], width: number): string[] {
  const next = row.map((value) => String(value ?? ''))
  while (next.length < width) next.push('')
  return next.slice(0, width)
}

function resetData() {
  rows.value = []
  columns.value = []
  fileName.value = ''
  preset.value = ''
  errorMessage.value = ''
  success.value = []
  failed.value = []
  skipped.value = []
  complete.value = false
  showColumnPicker.value = false
  cannotOpen.value = false
  cannotMessage.value = ''
}

function clearAll() {
  resetData()
  selectedType.value = ''
}

function setType(key: string) {
  resetData()
  selectedType.value = key
  const type = findImportType(key)
  columns.value = type ? type.fields.map((field) => field.key) : []
}

function onTypeChange(value: any) {
  const key = value ? String(value) : ''
  const option = IMPORT_OPTIONS.find((item) => item.key === key)
  if (!option) {
    clearAll()
    return
  }
  setType(option.type)
}

async function onSeedChange(value: any) {
  const key = value ? String(value) : ''
  const type = currentType.value
  if (!type) return
  if (!key) {
    resetData()
    columns.value = type.fields.map((field) => field.key)
    return
  }
  if (type.presets.some((option) => option.key === key)) {
    await loadPreset(key)
  }
}

const duplicateColumns = computed(() => {
  const seen = new Set<string>()
  const duplicates = new Set<string>()
  for (const key of columns.value) {
    if (!key) continue
    const field = fieldByKey.value.get(key)
    if (!field) continue
    if (seen.has(key)) duplicates.add(fieldLabel(field))
    seen.add(key)
  }
  return [...duplicates]
})

const missingRequired = computed(() => {
  const selected = new Set(columns.value.filter(Boolean))
  return (currentType.value?.fields ?? [])
    .filter((field) => field.required && !selected.has(field.key))
    .map(fieldLabel)
})

const columnError = computed(() => {
  if (duplicateColumns.value.length) {
    return t('importWizard.duplicateColumns', {
      columns: duplicateColumns.value.join(', '),
    })
  }
  if (missingRequired.value.length) {
    return t('importWizard.requiredNotSelected', {
      fields: missingRequired.value.join(', '),
    })
  }
  return ''
})

const statusText = computed(() => {
  if (!hasImporter.value) return ''
  if (loadingPreset.value) return t('importWizard.loadingPreset')
  if (isPreset.value) {
    const label = selectedPreset.value
      ? t(selectedPreset.value.labelKey)
      : preset.value
    return t('importWizard.presetStatus', {
      preset: label,
      n: rows.value.length,
    })
  }
  const count = rows.value.length
  const added =
    count === 1
      ? t('importWizard.rowsAddedOne')
      : t('importWizard.rowsAdded', { n: count })
  if (!fileName.value) return count ? added : ''
  if (!count) {
    return t('importWizard.noRowsFile', { file: fileName.value })
  }
  return `${t('importWizard.selectedFileStatus', { file: fileName.value })} ${added}`
})

const pickedFieldCount = computed(
  () => new Set(columns.value.filter(Boolean)).size,
)

const columnPickerActions = computed<DialogAction[]>(() => [
  {
    label: t('importWizard.done'),
    variant: 'solid',
    theme: 'gray',
    onClick: () => {
      showColumnPicker.value = false
    },
  },
])

const completeActions = computed<DialogAction[]>(() => {
  const actions: DialogAction[] = []
  if (failed.value.length) {
    actions.push({
      label: t('importWizard.fixFailed'),
      onClick: fixFailed,
    })
  } else if (success.value.length) {
    actions.push({ label: t('importWizard.showMe'), onClick: showMe })
  }
  actions.push({
    label: t('importWizard.done'),
    variant: 'solid',
    theme: 'gray',
    onClick: clearAll,
  })
  return actions
})

const cannotActions = computed<DialogAction[]>(() => [
  {
    label: t('importWizard.done'),
    variant: 'solid',
    theme: 'gray',
    onClick: () => {
      cannotOpen.value = false
    },
  },
])

const moreActions = computed(() => {
  const actions: {
    label: string
    icon: string
    theme?: 'red'
    onClick: () => void
  }[] = []
  if (hasImporter.value && hasRows.value) {
    actions.push({
      label: fileName.value
        ? t('importWizard.changeFile')
        : t('importWizard.selectFile'),
      icon: 'lucide-file-up',
      onClick: selectFile,
    })
  }
  if (hasImporter.value && !isPreset.value) {
    actions.push({
      label: t('importWizard.pickColumns'),
      icon: 'lucide-columns-3',
      onClick: () => {
        showColumnPicker.value = true
      },
    })
  }
  actions.push({
    label: t('importWizard.cancel'),
    icon: 'lucide-x',
    theme: 'red',
    onClick: cancelImport,
  })
  return actions
})

function formatWithCount(key: string, count: number): string {
  return count === 1 ? t(`${key}One`) : t(key, { n: count })
}

function showCannot(message: string) {
  cannotMessage.value = message
  cannotOpen.value = true
}

function selectFile() {
  fileInput.value?.click()
}

async function onFileChange(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file || !currentType.value) return
  errorMessage.value = ''
  preset.value = ''
  try {
    const text = await file.text()
    const parsed = parseCsv(text)
    if (!parsed.length) {
      showCannot(t('importWizard.invalidCsv'))
      return
    }
    const headerIndex = parsed
      .slice(0, 3)
      .findIndex((row) => row.some((cell) => findFieldByHeader(cell)))
    if (headerIndex >= 0) {
      const header = parsed[headerIndex]
      columns.value = header.map(
        (cell) => findFieldByHeader(cell)?.key ?? null,
      )
      rows.value = parsed
        .slice(headerIndex + 1)
        .map((row) => padRow(row, columns.value.length))
    } else {
      columns.value = parsed[0].map(() => null)
      rows.value = parsed.map((row) =>
        padRow(row, columns.value.length),
      )
    }
    fileName.value = file.name
    const message = statusText.value
    if (message) {
      if (rows.value.length) toast.info(message)
      else toast.warning(message)
    }
  } catch {
    showCannot(t('importWizard.invalidCsv'))
  }
}

function findFieldByHeader(header: string): ImportField | undefined {
  const normalized = header.trim().toLowerCase()
  if (!normalized) return undefined
  return (currentType.value?.fields ?? []).find((field) => {
    return (
      field.key.toLowerCase() === normalized ||
      t(field.labelKey).toLowerCase() === normalized
    )
  })
}

function setColumnField(index: number, value: string | null) {
  columns.value[index] = value ? String(value) : null
}

function setCell(rowIndex: number, colIndex: number, value: unknown) {
  if (!rows.value[rowIndex]) return
  rows.value[rowIndex][colIndex] = String(value ?? '')
}

function addRow() {
  if (!currentType.value || isPreset.value) return
  rows.value.push(columns.value.map(() => ''))
  toast.info(
    rows.value.length === 1
      ? t('importWizard.rowsAddedOne')
      : t('importWizard.rowsAdded', { n: rows.value.length }),
  )
}

function removeRow(index: number) {
  rows.value = rows.value.filter((_, rowIndex) => rowIndex !== index)
}

function isFieldPicked(key: string): boolean {
  return columns.value.includes(key)
}

function pickColumn(key: string, picked: boolean) {
  if (picked) {
    if (columns.value.includes(key)) return
    columns.value = [...columns.value, key]
    rows.value = rows.value.map((row) => [...row, ''])
    return
  }
  const keep = columns.value.map((columnKey) => columnKey !== key)
  columns.value = columns.value.filter((columnKey) => columnKey !== key)
  rows.value = rows.value.map((row) =>
    row.filter((_, index) => keep[index]),
  )
}

function cellErrorText(): string {
  const errors: string[] = []
  const isTemplate = currentType.value?.key === 'templates'
  const nameColumn = columns.value.indexOf('name')
  const seenTemplateNames = new Set<string>()
  rows.value.forEach((row, rowIndex) => {
    let continuation = false
    if (isTemplate) {
      const nameValue =
        nameColumn >= 0 ? String(row[nameColumn] ?? '').trim() : ''
      if (nameValue) {
        continuation = seenTemplateNames.has(nameValue)
        seenTemplateNames.add(nameValue)
      } else {
        continuation = seenTemplateNames.size > 0
      }
    }
    columns.value.forEach((key, columnIndex) => {
      if (!key) return
      const field = fieldByKey.value.get(key)
      if (!field?.required) return
      if (continuation && (key === 'name' || key === 'category')) return
      if (!String(row[columnIndex] ?? '').trim()) {
        errors.push(
          `(${t('importWizard.row', { n: rowIndex + 1 })}, ${fieldLabel(field)})`,
        )
      }
    })
  })
  if (!errors.length) return ''
  return t('importWizard.cellErrors', { cells: errors.join(', ') })
}

function saveTemplate() {
  if (!currentType.value) return
  const header = columns.value.flatMap((key) => {
    if (!key) return []
    const field = fieldByKey.value.get(key)
    return field ? [fieldLabel(field)] : []
  })
  const label = t(currentType.value.labelKey)
  const csv = toCsv([header])
  const url = URL.createObjectURL(
    new Blob([csv], { type: 'text/csv;charset=utf-8' }),
  )
  const link = document.createElement('a')
  link.href = url
  link.download = `${label} ${t('importWizard.templateSuffix')}.csv`
  link.click()
  URL.revokeObjectURL(url)
}

async function loadPreset(key?: string) {
  const type = currentType.value
  if (!type) return
  const selectedKey = key || type.presets[0]?.key
  if (!selectedKey) return
  loadingPreset.value = true
  errorMessage.value = ''
  preset.value = selectedKey
  let loaded = false
  try {
    const { data } = await api.get(`/imports/presets/${selectedKey}`)
    columns.value = type.fields.map((field) => field.key)
    rows.value = (data.rows ?? []).map((row: Record<string, unknown>) =>
      type.fields.map((field) => formatCell(row[field.key])),
    )
    loaded = true
  } catch (error: any) {
    preset.value = ''
    errorMessage.value = getErrorMessage(error)
  } finally {
    loadingPreset.value = false
  }
  if (loaded && statusText.value) {
    toast.info(statusText.value)
  }
}

async function importPreset() {
  if (preset.value === 'default-coa') {
    const { data } = await api.post('/coa/accounts/defaults/apply')
    success.value = [
      t('coa.applyDefaultDone', {
        created: data.created,
        skipped: data.skipped,
        bridgesFilled: data.bridgesFilled,
        templatesCreated: data.templatesCreated,
        templatesSkipped: data.templatesSkipped,
      }),
    ]
    skipped.value = []
    failed.value = []
    complete.value = true
    return
  }
  if (currentType.value?.key === 'templates') {
    const { data } = await api.post('/templates/defaults/apply', {
      preset: preset.value,
    })
    success.value = [
      t('templates.list.defaultsInstalled', {
        created: data.templatesCreated,
        skipped: data.templatesSkipped,
      }),
    ]
    skipped.value = []
    failed.value = []
    complete.value = true
    return
  }
  await importRows()
}

async function importRows() {
  const payloadRows = rows.value.map((row) => {
    const entry: Record<string, string> = {}
    columns.value.forEach((key, index) => {
      if (!key) return
      entry[key] = String(row[index] ?? '').trim()
    })
    return entry
  })
  const { data } = await api.post(`/imports/${selectedType.value}`, {
    rows: payloadRows,
  })
  success.value = data.success ?? []
  failed.value = (data.failed ?? []).map((item: FailedRow) => ({
    name: item.name,
    message: item.message,
    rows: item.rows ?? [],
  }))
  skipped.value = data.skipped ?? []
  complete.value = true
}

async function importData() {
  if (isMakingEntries.value || !canImportData.value) return
  const message = columnError.value || cellErrorText()
  if (message) {
    showCannot(message)
    return
  }
  isMakingEntries.value = true
  errorMessage.value = ''
  try {
    if (isPreset.value) await importPreset()
    else await importRows()
  } catch (error: any) {
    showCannot(getErrorMessage(error))
  } finally {
    isMakingEntries.value = false
  }
}

function cancelImport() {
  clearAll()
  toast.info(t('importWizard.cancelled'))
  void router.replace({ query: {} })
}

function fixFailed() {
  const keep = new Set(failed.value.flatMap((item) => item.rows ?? []))
  rows.value = rows.value.filter((_, index) => keep.has(index))
  success.value = []
  failed.value = []
  skipped.value = []
  complete.value = false
}

function showMe() {
  const name = selectedType.value === 'accounts' ? 'Accounts' : 'Templates'
  clearAll()
  void router.push({ name })
}

function onCompleteOpen(open: boolean) {
  if (!open) complete.value = false
}

function importRowKey(_row: string[], index: number): number {
  return index
}

async function applyRouteQuery() {
  const typeKey = String(route.query.type ?? '')
  const type = findImportType(typeKey)
  if (!type) {
    clearAll()
    return
  }
  setType(type.key)
  const requestedPreset = String(route.query.preset ?? '')
  const presetKey =
    requestedPreset === 'default'
      ? type.presets[0]?.key
      : type.presets.find((option) => option.key === requestedPreset)?.key
  if (presetKey) {
    await loadPreset(presetKey)
  }
}

onMounted(() => {
  void applyRouteQuery()
})

watch(
  () => [
    String(route.query.type ?? ''),
    String(route.query.preset ?? ''),
  ],
  () => {
    void applyRouteQuery()
  },
)
</script>

<template>
  <AppPageHeader :title="t('importWizard.title')">
    <template #actions>
      <Dropdown v-if="hasImporter" :options="moreActions" align="end">
        <template #trigger>
          <Button
            variant="subtle"
            theme="gray"
            icon="lucide-ellipsis"
            :label="t('importWizard.more')"
            :tooltip="t('importWizard.more')"
            :disabled="isMakingEntries"
          />
        </template>
      </Dropdown>
      <Button
        v-if="hasImporter && !isPreset"
        variant="subtle"
        theme="gray"
        icon-left="lucide-plus"
        :label="t('importWizard.addRow')"
        :tooltip="t('importWizard.addRow')"
        :disabled="isMakingEntries"
        @click="addRow"
      />
      <Button
        v-if="hasImporter"
        variant="subtle"
        theme="gray"
        icon-left="lucide-download"
        :label="t('importWizard.saveTemplate')"
        @click="saveTemplate"
      />
      <Button
        v-if="canImportData"
        variant="solid"
        theme="gray"
        :label="t('importWizard.importData')"
        :loading="isMakingEntries"
        :disabled="Boolean(columnError) || isMakingEntries"
        @click="importData"
      />
      <Button
        v-if="hasImporter && !canImportData"
        variant="solid"
        theme="gray"
        :label="t('importWizard.selectFile')"
        :loading="loadingPreset"
        :disabled="loadingPreset"
        @click="selectFile"
      />
    </template>
    <template #suffix>
      <Dropdown v-if="hasImporter" :options="moreActions" align="end">
        <template #trigger>
          <Button
            variant="ghost"
            theme="gray"
            icon="lucide-ellipsis"
            :tooltip="t('importWizard.more')"
            :aria-label="t('importWizard.more')"
            :disabled="isMakingEntries"
          />
        </template>
      </Dropdown>
      <Button
        v-if="hasImporter && !isPreset"
        variant="ghost"
        theme="gray"
        icon="lucide-plus"
        :tooltip="t('importWizard.addRow')"
        :aria-label="t('importWizard.addRow')"
        :disabled="isMakingEntries"
        @click="addRow"
      />
      <Button
        v-if="hasImporter"
        variant="ghost"
        theme="gray"
        icon="lucide-download"
        :tooltip="t('importWizard.saveTemplate')"
        :aria-label="t('importWizard.saveTemplate')"
        @click="saveTemplate"
      />
      <Button
        v-if="canImportData"
        variant="solid"
        theme="gray"
        :label="t('importWizard.importData')"
        :loading="isMakingEntries"
        :disabled="Boolean(columnError) || isMakingEntries"
        @click="importData"
      />
      <Button
        v-else-if="hasImporter"
        variant="solid"
        theme="gray"
        :label="t('importWizard.selectFile')"
        :loading="loadingPreset"
        :disabled="loadingPreset"
        @click="selectFile"
      />
    </template>
  </AppPageHeader>

  <div
    class="mx-auto flex min-h-[calc(100dvh-7rem)] w-full max-w-6xl flex-col px-5 sm:min-h-[calc(100dvh-3rem)]"
  >
    <div class="flex min-h-0 flex-1 flex-col">
      <div
        class="flex min-h-16 flex-wrap items-center gap-2 border-b border-outline-gray-1 py-3"
      >
        <Select
          :model-value="selectedOption"
          :options="importTypeOptions"
          :placeholder="t('importWizard.selectImportType')"
          :aria-label="t('importWizard.importType')"
          class="w-56 shrink-0"
          size="md"
          variant="outline"
          @update:model-value="onTypeChange"
        />
        <Select
          v-if="hasImporter"
          :model-value="selectedSeed"
          :options="seedOptions"
          :placeholder="t('importWizard.seedPlaceholder')"
          :aria-label="t('importWizard.seedLabel')"
          class="w-64 shrink-0"
          size="md"
          variant="outline"
          :disabled="loadingPreset"
          @update:model-value="onSeedChange"
        />
        <p
          v-if="columnError || errorMessage"
          class="text-p-sm text-ink-red-5"
        >
          {{ columnError || errorMessage }}
        </p>
      </div>

      <div
        v-if="loadingPreset"
        class="flex flex-1 items-center justify-center py-10"
      >
        <Spinner />
      </div>
      <ScrollArea
        v-else-if="hasImporter"
        orientation="both"
        class="-mx-5 min-h-0 flex-1"
        viewport-class="px-5 pb-10"
      >
        <List
          v-if="rows.length"
          :columns="gridColumns"
          :row-height="48"
          class="w-max min-w-full list-gap-4 list-row-px-3"
        >
          <ListHeader class="sticky top-0 z-10 bg-surface-base">
            <ListHeaderCell class="justify-center">#</ListHeaderCell>
            <ListHeaderCell
              v-for="(_, index) in columns"
              :key="index"
              class="[&>span]:min-w-0 [&>span]:flex-1"
            >
              <Select
                :model-value="columns[index] ?? ''"
                :options="columnOptions"
                :aria-label="t('importWizard.column')"
                :required="isColumnRequired(index)"
                class="w-full min-w-0"
                :class="
                  isColumnRequired(index)
                    ? '!border-outline-red-3'
                    : ''
                "
                size="md"
                variant="outline"
                :disabled="isPreset"
                @update:model-value="
                  (value: any) => setColumnField(index, value || null)
                "
              />
            </ListHeaderCell>
          </ListHeader>
          <ListRows :items="rows" :row-key="importRowKey">
            <template #default="{ item: row, index: ridx, value }">
              <ListRow :value="value">
                <ListCell class="justify-center">
                  <Button
                    v-if="!isPreset"
                    variant="ghost"
                    theme="red"
                    size="xs"
                    icon="lucide-x"
                    :label="t('importWizard.removeRow', { n: ridx + 1 })"
                    :tooltip="t('importWizard.removeRow', { n: ridx + 1 })"
                    @click.stop="removeRow(ridx)"
                  />
                  <span v-else class="text-p-sm tabular-nums text-ink-gray-5">
                    {{ ridx + 1 }}
                  </span>
                </ListCell>
                <ListCell
                  v-for="(_, cidx) in columns"
                  :key="`${ridx}-${cidx}`"
                  class="min-w-0 self-center"
                >
                  <TextInput
                    :model-value="row[cidx] ?? ''"
                    :aria-label="columnLabel(cidx)"
                    :placeholder="columnPlaceholder(cidx)"
                    :required="isColumnRequired(cidx)"
                    class="w-full min-w-0"
                    :class="
                      isColumnRequired(cidx)
                        ? '[&_input]:!border-outline-red-3'
                        : ''
                    "
                    size="md"
                    variant="outline"
                    :disabled="isPreset || !columns[cidx]"
                    @update:model-value="
                      (value: any) => setCell(ridx, cidx, value)
                    "
                  />
                </ListCell>
              </ListRow>
            </template>
          </ListRows>
        </List>
        <p v-else class="py-10 text-center text-p-sm text-ink-gray-4">
          {{ t('importWizard.noRows') }}
        </p>
      </ScrollArea>
      <div
        v-else
        class="flex flex-1 flex-col items-center justify-center gap-3 py-10 text-center"
      >
        <span
          class="lucide-file-up size-8 text-ink-gray-4"
          aria-hidden="true"
        />
        <p class="text-p-sm text-ink-gray-5">
          {{ t('importWizard.setImportType') }}
        </p>
      </div>
    </div>
  </div>

  <input
    ref="fileInput"
    type="file"
    accept=".csv,text/csv"
    class="hidden"
    @change="onFileChange"
  />

  <Dialog
    v-model:open="showColumnPicker"
    :title="t('importWizard.pickColumnsTitle')"
    :actions="columnPickerActions"
  >
    <div class="space-y-3">
      <div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
        <Checkbox size="md"
          v-for="field in currentType?.fields ?? []"
          :key="field.key"
          :model-value="isFieldPicked(field.key)"
          :label="fieldLabel(field)"
          :disabled="field.required && isFieldPicked(field.key)"
          @update:model-value="
            (value: any) => pickColumn(field.key, Boolean(value))
          "
        />
      </div>
      <p class="text-p-sm text-ink-gray-5">
        {{ t('importWizard.fieldsSelected', { n: pickedFieldCount }) }}
      </p>
    </div>
  </Dialog>

  <Dialog
    :open="complete"
    :title="t('importWizard.importComplete')"
    :actions="completeActions"
    @update:open="onCompleteOpen"
  >
    <div class="space-y-4 text-p-base text-ink-gray-8">
      <div v-if="success.length > 0">
        <div class="flex items-center justify-between gap-4 pb-2">
          <p class="text-base-semibold text-ink-gray-8">
            {{ t('importWizard.success') }}
          </p>
          <p class="text-sm text-ink-gray-5">
            {{ formatWithCount('importWizard.entriesImported', success.length) }}
          </p>
        </div>
        <ScrollArea viewport-class="max-h-40">
          <div
            v-for="(name, index) in success"
            :key="`${name}-${index}`"
            class="flex items-start gap-3 py-1.5"
          >
            <div class="w-6 flex-shrink-0 text-end">{{ index + 1 }}.</div>
            <p class="min-w-0 flex-1 break-words">{{ name }}</p>
          </div>
        </ScrollArea>
      </div>

      <div v-if="failed.length > 0">
        <div class="flex items-center justify-between gap-4 pb-2">
          <p class="text-base-semibold text-ink-gray-8">
            {{ t('importWizard.failed') }}
          </p>
          <p class="text-sm text-ink-gray-5">
            {{ formatWithCount('importWizard.entriesFailed', failed.length) }}
          </p>
        </div>
        <ScrollArea viewport-class="max-h-40">
          <div
            v-for="(item, index) in failed"
            :key="`${item.name}-${index}`"
            class="grid grid-cols-[1.5rem_minmax(6rem,auto)_minmax(0,1fr)] gap-3 py-1.5"
          >
            <div class="text-end">{{ index + 1 }}.</div>
            <p class="min-w-0 break-words">{{ item.name }}</p>
            <p class="min-w-0 break-words text-ink-gray-7">
              {{ errorText(item.message) }}
            </p>
          </div>
        </ScrollArea>
      </div>

      <div v-if="skipped.length > 0">
        <p class="pb-2 text-base-semibold text-ink-gray-8">
          {{ t('importWizard.skipped') }}
        </p>
        <ScrollArea viewport-class="max-h-40">
          <div
            v-for="(name, index) in skipped"
            :key="`${name}-${index}`"
            class="flex items-start gap-3 py-1.5"
          >
            <div class="w-6 flex-shrink-0 text-end">{{ index + 1 }}.</div>
            <p class="min-w-0 flex-1 break-words">{{ name }}</p>
          </div>
        </ScrollArea>
      </div>

      <p
        v-if="failed.length === 0 && success.length === 0"
        class="text-ink-gray-8"
      >
        {{ t('importWizard.noEntries') }}
      </p>
    </div>
  </Dialog>

  <Dialog
    v-model:open="cannotOpen"
    :title="t('importWizard.cannotImport')"
    :actions="cannotActions"
  >
    <p class="whitespace-pre-line text-p-base text-ink-gray-7">
      {{ cannotMessage }}
    </p>
  </Dialog>
</template>
