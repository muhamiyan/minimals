import { computed, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'

interface RouterHistoryState {
  back: string | null
  forward: string | null
}

/**
 * Whether the router history has a previous or next entry. Vue Router stores
 * both positions on `window.history.state`, so a back/forward control can be
 * disabled instead of navigating nowhere.
 */
export function useRouterHistory() {
  const router = useRouter()
  const state = ref<RouterHistoryState>({ back: null, forward: null })

  function sync(): void {
    const current = window.history.state as Partial<RouterHistoryState> | null
    state.value = {
      back: current?.back ?? null,
      forward: current?.forward ?? null,
    }
  }

  sync()
  const stop = router.afterEach(() => sync())
  onUnmounted(stop)

  return {
    canGoBack: computed(() => state.value.back !== null),
    canGoForward: computed(() => state.value.forward !== null),
  }
}
