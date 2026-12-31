<script setup lang="ts">
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'

const props = withDefaults(
  defineProps<{
    document: string
    width?: number
    height?: number
    scale?: number
  }>(),
  {
    width: 21,
    height: 29.7,
    scale: 0.65,
  },
)

const { t } = useI18n()
const frame = ref<HTMLIFrameElement | null>(null)

const innerStyle = computed(() => ({
  width: `${props.width}cm`,
  height: `${props.height}cm`,
  transform: `scale(${props.scale})`,
  transformOrigin: 'top left',
}))

const outerStyle = computed(() => ({
  width: `calc(${props.scale} * ${props.width}cm)`,
  height: `calc(${props.scale} * ${props.height}cm)`,
}))

function print() {
  frame.value?.contentWindow?.print()
}

defineExpose({ print })
</script>

<template>
  <div class="overflow-hidden" :style="outerStyle">
    <iframe
      ref="frame"
      class="block border-0"
      :title="t('print.preview')"
      :srcdoc="props.document"
      sandbox="allow-same-origin allow-modals"
      :style="innerStyle"
    />
  </div>
</template>
