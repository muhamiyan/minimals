<script setup lang="ts">
import { Button, ErrorMessage, FormControl, TabButtons, dialog, toast, Spinner } from 'frappe-ui'
import { Editor, EditorContent, EditorFixedMenu, RichTextKit, articleToolbar } from 'frappe-ui/editor'
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'

import CoverImageField from '@/shared/components/CoverImageField.vue'

import { fetchCsrfToken } from '@/shared/api'
import AppPageHeader from '@/shared/shell/AppPageHeader.vue'

import { useProgramStore } from '../store'

const route = useRoute()
const router = useRouter()
const programs = useProgramStore()
const { t } = useI18n()

const isEdit = computed(() => route.name === 'ProgramAdminEdit')
const slug = computed(() => String(route.params.slug || ''))

const form = reactive({
  title: '',
  slug: '',
  level: '',
  body: '',
  status: 'draft',
  coverImage: '',
  registrationUrl: '',
  registrationHours: '',
  order: 0,
})
const saving = ref(false)
const deleting = ref(false)
const activeTab = ref<'info' | 'admisi'>('info')

const tabOptions = computed(() => [
  { value: 'info', label: t('program.admin.tab.info') },
  { value: 'admisi', label: t('program.admin.tab.admisi') },
])

const pageTitle = computed(() =>
  isEdit.value ? t('program.admin.editProgram') : t('program.admin.newProgram'),
)
const gateReady = computed(() => !isEdit.value || programs.checked)
const canSave = computed(
  () => Boolean(form.title.trim() && form.body.trim() && !saving.value),
)

onMounted(async () => {
  programs.clearError()
  await fetchCsrfToken().catch(() => '')
  if (isEdit.value) {
    const loaded = await programs.fetchProgram(slug.value)
    if (loaded && programs.program) {
      form.title = programs.program.title
      form.slug = programs.program.slug
      form.level = programs.program.level
      form.body = programs.program.body
      form.status = programs.program.status
      form.coverImage = programs.program.coverImage ?? ''
      form.registrationUrl = programs.program.registrationUrl ?? ''
      form.registrationHours = programs.program.registrationHours ?? ''
      form.order = programs.program.order
    }
  }
})

function onEditorChange(value: unknown) {
  if (typeof value === 'string') form.body = value
}

async function onSave() {
  if (!canSave.value) return
  saving.value = true
  const payload = {
    title: form.title.trim(),
    level: form.level.trim(),
    body: form.body,
    status: form.status,
    coverImage: form.coverImage,
    registrationUrl: form.registrationUrl.trim(),
    registrationHours: form.registrationHours.trim(),
    order: form.order,
  }
  const saved = isEdit.value
    ? await programs.updateProgram(slug.value, payload)
    : await programs.createProgram({ ...payload, slug: form.slug.trim() || undefined })
  saving.value = false
  if (saved) {
    toast.success(
      t(isEdit.value ? 'program.admin.toast.updated' : 'program.admin.toast.created'),
    )
    router.push({ name: 'ProgramAdminList' })
  } else {
    toast.error(programs.error)
  }
}

function onDelete() {
  dialog.danger({
    title: t('program.admin.confirm.title'),
    message: t('program.admin.confirm.message'),
    onConfirm: async () => {
      deleting.value = true
      const removed = await programs.removeProgram(slug.value)
      deleting.value = false
      if (removed) {
        toast.success(t('program.admin.toast.deleted'))
        router.push({ name: 'ProgramAdminList' })
      } else {
        toast.error(programs.error)
      }
    },
  })
}
</script>

<template>
  <AppPageHeader />

  <div v-if="!gateReady" class="flex justify-center py-10">
    <Spinner />
  </div>
  <div v-else class="mx-auto w-full max-w-2xl px-5 py-6">
    <p v-if="isEdit" class="mb-6 text-p-sm text-ink-gray-5">/{{ slug }}</p>

    <ErrorMessage v-if="programs.error && !saving" :message="programs.error" />

    <div v-if="isEdit && programs.loadingProgram" class="space-y-4">
      <div class="h-10 w-2/3 rounded-4 bg-surface-elevation-2 animate-pulse" />
      <div class="h-10 w-1/3 rounded-4 bg-surface-elevation-2 animate-pulse" />
      <div class="h-72 rounded-6 bg-surface-elevation-2 animate-pulse" />
    </div>

    <form v-else class="space-y-5" @submit.prevent="onSave">
      <TabButtons
        v-model="activeTab"
        :options="tabOptions"
        :aria-label="t('program.admin.tab.aria')"
        fluid
      />

      <template v-if="activeTab === 'info'">
        <FormControl
          v-model="form.title"
          :label="t('program.admin.form.title')"
          :placeholder="t('program.admin.form.titlePlaceholder')"
          required
        />
        <FormControl
          v-if="!isEdit"
          v-model="form.slug"
          :label="t('program.admin.form.slug')"
          placeholder="generated-from-title"
          :description="t('program.admin.form.slugHint')"
        />
        <div class="grid gap-4 sm:grid-cols-2">
          <FormControl
            v-model="form.level"
            :label="t('program.admin.form.level')"
            :placeholder="t('program.admin.form.levelPlaceholder')"
          />
          <FormControl
            v-model.number="form.order"
            type="number"
            :label="t('program.admin.form.order')"
          />
        </div>
        <FormControl
          v-model="form.status"
          type="select"
          :label="t('program.admin.form.status')"
          :options="[
            { label: t('program.admin.form.draft'), value: 'draft' },
            { label: t('program.admin.form.published'), value: 'published' },
          ]"
        />

        <CoverImageField
          v-model="form.coverImage"
          label-key="program.admin.form.cover"
          upload-label-key="program.admin.form.uploadCover"
          remove-label-key="program.admin.form.remove"
          uploading-label-key="program.admin.form.uploading"
        />

        <div>
          <div class="mb-1.5 text-base-medium text-ink-gray-7">
            {{ t('program.admin.form.body') }}
          </div>
          <div
            class="overflow-hidden rounded-6 border border-outline-gray-1 bg-surface-elevation-2 focus-within:border-outline-gray-3"
          >
            <Editor
              :model-value="form.body"
              :extensions="[RichTextKit]"
              format="html"
              :placeholder="t('program.admin.form.bodyPlaceholder')"
              @change="onEditorChange"
            >
              <template #default>
                <div class="border-b border-outline-gray-1 px-2 py-1.5">
                  <EditorFixedMenu :items="articleToolbar" size="sm" />
                </div>
                <EditorContent class="min-h-72 px-4 py-3" />
              </template>
            </Editor>
          </div>
        </div>
      </template>

      <template v-else>
        <FormControl
          v-model="form.registrationUrl"
          :label="t('program.admin.form.registrationUrl')"
          :placeholder="t('program.admin.form.registrationUrlPlaceholder')"
          :description="t('program.admin.form.registrationUrlHint')"
        />

        <FormControl
          v-model="form.registrationHours"
          :label="t('program.admin.form.registrationHours')"
          :placeholder="t('program.admin.form.registrationHoursPlaceholder')"
          :description="t('program.admin.form.registrationHoursHint')"
        />
      </template>

      <div class="flex items-center justify-between gap-3 pt-2">
        <Button
          v-if="isEdit"
          type="button"
          :label="t('program.admin.actions.delete')"
          variant="subtle"
          theme="red"
          icon-left="lucide-trash-2"
          :loading="deleting"
          @click="onDelete"
        />
        <span v-else />
        <div class="flex items-center gap-2">
          <Button
            type="button"
            :label="t('program.admin.actions.cancel')"
            variant="ghost"
            :route="{ name: 'ProgramAdminList' }"
          />
          <Button
            type="submit"
            :label="t('program.admin.actions.save')"
            variant="solid"
            theme="gray"
            icon-left="lucide-check"
            :loading="saving"
            :disabled="!canSave"
          />
        </div>
      </div>
    </form>
  </div>
</template>
