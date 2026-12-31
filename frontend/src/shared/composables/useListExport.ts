import { ref } from 'vue'

/**
 * State for the list export flow: the dialog's open flag, the rows it shows,
 * and a loading flag for the button while every page is fetched.
 */
export function useListExport() {
  const open = ref(false)
  const rows = ref<unknown[]>([])
  const loading = ref(false)

  /** Fetches every row, then opens the dialog. Returns false when empty. */
  async function prepare(
    fetchAll: () => Promise<unknown[] | null | undefined>,
  ): Promise<boolean> {
    loading.value = true
    try {
      const all = await fetchAll()
      if (!all?.length) return false
      rows.value = all
      open.value = true
      return true
    } finally {
      loading.value = false
    }
  }

  return { open, rows, loading, prepare }
}
