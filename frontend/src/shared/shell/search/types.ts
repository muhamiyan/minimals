import type { ComputedRef } from 'vue'

export interface SearchEntry {
  id: string
  /** Group key used by the palette's filter buttons. */
  group: string
  groupLabel: string
  label: string
  /** Secondary text shown after the label. */
  description?: string
  /** Trailing badge, usually the document type. */
  badge?: string
  /** Document type, used by the "more filters" row. */
  schema?: string
  schemaLabel?: string
  keywords?: string[]
  action: () => void | Promise<void>
}

export interface ShellSearchProvider {
  entries: ComputedRef<SearchEntry[]>
  loading?: ComputedRef<boolean>
  /** Called when the palette opens, e.g. to fetch documents. */
  onOpen?: () => void
  /** Called when the palette closes, e.g. to cancel pending searches. */
  onClose?: () => void
  /** Called on every query change, e.g. to search documents server-side. */
  onQueryChange?: (query: string) => void
}
