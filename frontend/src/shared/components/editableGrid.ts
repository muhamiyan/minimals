export interface GridOption {
  label: string
  value: string
}

export type GridColumnType = 'text' | 'number' | 'select' | 'account' | 'action'

export interface GridColumn {
  id: string
  label: string
  description?: string
  type: GridColumnType
  width?: number
  align?: 'left' | 'right' | 'center'
  options?: GridOption[]
  required?: boolean
}