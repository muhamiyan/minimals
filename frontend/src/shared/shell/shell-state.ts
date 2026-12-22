import { ref, watch } from 'vue'

const STORAGE_KEY = 'minimals.shell'
const DEFAULT_WIDTH = 224

interface PersistedShellState {
  sidebarVisible: boolean
  sidebarWidth: number
}

function readPersisted(): Partial<PersistedShellState> {
  if (typeof window === 'undefined') return {}
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    return raw ? (JSON.parse(raw) as Partial<PersistedShellState>) : {}
  } catch {
    return {}
  }
}

const persisted = readPersisted()

export const sidebarVisible = ref(persisted.sidebarVisible ?? true)
export const sidebarWidth = ref(
  typeof persisted.sidebarWidth === 'number' && persisted.sidebarWidth > 0
    ? persisted.sidebarWidth
    : DEFAULT_WIDTH,
)

let saveTimer: ReturnType<typeof setTimeout> | null = null

watch([sidebarVisible, sidebarWidth], ([visible, width]) => {
  if (typeof window === 'undefined') return
  if (saveTimer) clearTimeout(saveTimer)
  // A drag changes the width on every mousemove; write once it settles.
  saveTimer = setTimeout(() => {
    try {
      window.localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ sidebarVisible: visible, sidebarWidth: width }),
      )
    } catch {
      // Storage can be unavailable (private mode, quota); the shell still works.
    }
  }, 200)
})

export function toggleSidebar(show?: boolean): void {
  sidebarVisible.value = typeof show === 'boolean' ? show : !sidebarVisible.value
}
