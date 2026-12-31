declare module 'frappe-datatable' {
  export interface DataTableColumn {
    id?: string
    name?: string
    content?: string
    width?: number | null
    align?: 'left' | 'right' | 'center'
    editable?: boolean
    sortable?: boolean
    dropdown?: boolean
    resizable?: boolean
    format?: (value: unknown, row: unknown, column: unknown, data: unknown) => string
    [key: string]: unknown
  }

  export interface DataTableOptions {
    columns: DataTableColumn[]
    data: unknown[]
    serialNoColumn?: boolean
    checkboxColumn?: boolean
    clusterize?: boolean
    sortable?: boolean
    cellHeight?: number
    noDataMessage?: string
    disableReorderColumn?: boolean
    getEditor?: (
      colIndex: number,
      rowIndex: number,
      value: unknown,
      parent: HTMLElement,
      column: DataTableColumn,
      row: unknown,
      data: unknown,
    ) =>
      | {
          initValue: (value: unknown, rowIndex?: number, column?: DataTableColumn) => void
          getValue: () => unknown
          setValue?: (value: unknown, rowIndex?: number, column?: DataTableColumn) => unknown
        }
      | false
      | undefined
    events?: Record<string, (...args: unknown[]) => void>
    [key: string]: unknown
  }

  export default class DataTable {
    constructor(wrapper: HTMLElement | string, options: DataTableOptions)
    refresh(data?: unknown[], columns?: DataTableColumn[]): void
    appendRows(rows: unknown[]): void
    destroy(): void
    on(event: string, handler: (...args: unknown[]) => void): void
    getRows(): unknown[]
    getColumns(): DataTableColumn[]
    cellmanager: {
      activateEditing(cell: HTMLElement): void
      deactivateEditing(submitValue?: boolean): void
      $editingCell: HTMLElement | null
    }
  }
}
