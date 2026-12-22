<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from 'vue'
import { Popover } from 'frappe-ui'

const props = withDefaults(
  defineProps<{
    initialX: number
    minX?: number
    maxX?: number
    label: string
    /** The side dragging towards widens the panel: left for a panel on the right, right for a sidebar. */
    growsTo?: 'left' | 'right'
  }>(),
  { growsTo: 'left' },
)

const emit = defineEmits<{
  resize: [width: number]
  resizing: [resizing: boolean]
}>()

const x = ref(0)
const delta = ref(0)
const xOnMouseDown = ref(0)
const resizing = ref(false)

const direction = computed(() => (props.growsTo === 'left' ? 1 : -1))

const value = computed(() => {
  let next = delta.value + xOnMouseDown.value
  if (typeof props.minX === 'number') next = Math.max(props.minX, next)
  if (typeof props.maxX === 'number') next = Math.min(props.maxX, next)
  return next
})

function resizeWithKeyboard(step: number): void {
  const next = Math.min(
    props.maxX ?? Infinity,
    Math.max(props.minX ?? 0, props.initialX + step),
  )
  emit('resize', next)
}

function mouseUpListener(event: MouseEvent): void {
  event.preventDefault()
  x.value = event.clientX
  setResizing(false)
  emit('resize', value.value)
  removeListeners()
}

function mouseMoveListener(event: MouseEvent): void {
  event.preventDefault()
  delta.value = (x.value - event.clientX) * direction.value
  emit('resize', value.value)
}

function removeListeners(): void {
  document.removeEventListener('mousemove', mouseMoveListener)
  document.removeEventListener('mouseup', mouseUpListener)
}

function setResizing(next: boolean): void {
  resizing.value = next
  emit('resizing', next)

  if (next) {
    delta.value = 0
    document.body.style.cursor = 'col-resize'
  } else {
    document.body.style.cursor = ''
  }
}

function onMouseDown(event: MouseEvent): void {
  event.preventDefault()
  x.value = event.clientX
  xOnMouseDown.value = props.initialX
  setResizing(true)
  document.addEventListener('mousemove', mouseMoveListener)
  document.addEventListener('mouseup', mouseUpListener)
}

onBeforeUnmount(() => {
  removeListeners()
  if (resizing.value) document.body.style.cursor = ''
})
</script>

<template>
  <Popover :open="resizing" :side="growsTo" :offset="8">
    <template #trigger>
      <div
        class="h-full bg-surface-gray-4 transition-opacity hover:opacity-100 focus-visible:opacity-100"
        :class="resizing ? 'opacity-100' : 'opacity-0'"
        style="width: 3px; cursor: col-resize; margin-inline-start: -3px"
        role="separator"
        tabindex="0"
        aria-orientation="vertical"
        :aria-label="label"
        :aria-valuenow="value"
        :aria-valuemin="minX"
        :aria-valuemax="maxX"
        @keydown.left.prevent="resizeWithKeyboard(8 * direction)"
        @keydown.right.prevent="resizeWithKeyboard(-8 * direction)"
        @mousedown="onMouseDown"
      />
    </template>
    <div class="min-w-8 text-center text-sm tabular-nums">{{ value }}</div>
  </Popover>
</template>
