export type ReportFieldType =
  | 'text'
  | 'number'
  | 'currency'
  | 'date'
  | 'int'

export type ReportAlign = 'left' | 'right' | 'center'

export interface ReportColumn {
  key: string
  label: string
  type: ReportFieldType
  align?: ReportAlign
  width?: number
}

export interface ReportCell {
  value: string
  rawValue?: string | number | null
  align?: ReportAlign
  bold?: boolean
  italic?: boolean
  color?: 'red' | 'green'
  indent?: number
}

export interface ReportRow {
  id: string
  cells: ReportCell[]
  level?: number
  isGroup?: boolean
  isSummary?: boolean
  isTotal?: boolean
  isEmpty?: boolean
  transactionId?: string | null
}

export interface ReportFilterOption {
  label: string
  value: string
}

export type ReportFilterField =
  | {
      type: 'dateRange'
      key: string
      fromKey: string
      toKey: string
      label: string
      required?: boolean
    }
  | {
      type: 'select'
      key: string
      label: string
      placeholder?: string
      allowAll?: boolean
      options: ReportFilterOption[]
    }
  | {
      type: 'date'
      key: string
      label: string
      required?: boolean
    }
  | {
      type: 'int'
      key: string
      label: string
      min?: number
    }
  | {
      type: 'checkbox'
      key: string
      label: string
    }
  | {
      type: 'tabs'
      key: string
      label: string
      options: ReportFilterOption[]
    }

export interface ReportPhoneValueColumn {
  key: string
  label: string
  width?: number
}

export interface ReportPhoneTreeLayout {
  type: 'tree'
  labelKey: string
  values: ReportPhoneValueColumn[]
  selectableColumns?: ReportPhoneValueColumn[]
  scroll?: boolean
}

export interface ReportPhoneEntriesLayout {
  type: 'entries'
  titleKey: string
  dateKey: string
  metaKeys: string[]
  debitKey: string
  creditKey: string
  balanceKey: string
}

export type ReportPhoneLayout =
  | ReportPhoneTreeLayout
  | ReportPhoneEntriesLayout

export interface ReportColumnGroup {
  key: string
  label: string
}

export interface ReportExportRow {
  [key: string]: string | number | null
}
