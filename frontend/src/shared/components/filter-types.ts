export type FilterFieldType = 'Select' | 'Link' | 'Check' | 'Text' | 'Date'

export type FilterCondition =
  | '='
  | '!='
  | 'like'
  | 'not like'
  | '>='
  | '<='
  | 'is set'
  | 'is not set'

export interface FilterOption {
  label: string
  value: string | number
}

export interface FilterField {
  fieldname: string
  label: string
  fieldtype: FilterFieldType
  options?: FilterOption[]
  /** Overrides the conditions offered for the field's type. */
  conditions?: FilterCondition[]
}

export interface FilterRow {
  id: string
  fieldname: string
  condition: FilterCondition
  value: string | number | boolean | null
}

const DEFAULT_CONDITIONS: Record<FilterFieldType, FilterCondition[]> = {
  Select: ['=', '!='],
  Link: ['=', '!='],
  Check: ['='],
  Text: ['like', 'not like', '=', '!='],
  Date: ['=', '!=', '>=', '<='],
}

let nextId = 0

export function conditionsFor(field?: FilterField): FilterCondition[] {
  if (!field) return []
  return field.conditions ?? DEFAULT_CONDITIONS[field.fieldtype]
}

export function isValuelessCondition(condition: FilterCondition): boolean {
  return condition === 'is set' || condition === 'is not set'
}

export function newFilterRow(fields: FilterField[]): FilterRow {
  const field = fields[0]
  return {
    id: `filter-${++nextId}`,
    fieldname: field?.fieldname ?? '',
    condition: conditionsFor(field)[0] ?? '=',
    value: null,
  }
}

/** Drops half-filled rows and clones so the draft never mutates applied filters. */
export function normalizeFilterRows(rows: FilterRow[]): FilterRow[] {
  return rows
    .filter(
      (row) =>
        row.fieldname &&
        (isValuelessCondition(row.condition) ||
          (row.value !== null && row.value !== '')),
    )
    .map((row) => ({ ...row }))
}
