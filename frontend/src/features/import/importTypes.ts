export interface ImportField {
  key: string
  labelKey: string
  required?: boolean
  options?: string[]
}

export interface ImportPresetDef {
  key: string
  labelKey: string
}

export interface ImportTypeDef {
  key: 'accounts' | 'templates'
  labelKey: string
  fields: ImportField[]
  presets: ImportPresetDef[]
}

export interface ImportOption {
  key: string
  type: 'accounts' | 'templates'
  labelKey: string
  presetKey?: string
}

export const IMPORT_OPTIONS: ImportOption[] = [
  {
    key: 'accounts',
    type: 'accounts',
    labelKey: 'importWizard.types.accounts',
  },
  {
    key: 'templates',
    type: 'templates',
    labelKey: 'importWizard.types.templates',
  },
]

export const IMPORT_TYPES: ImportTypeDef[] = [
  {
    key: 'accounts',
    labelKey: 'importWizard.types.accounts',
    presets: [
      {
        key: 'default-coa',
        labelKey: 'importWizard.presets.accounts',
      },
      {
        key: 'erpnext-coa',
        labelKey: 'importWizard.presets.erpnext',
      },
      {
        key: 'erpnext-id-coa',
        labelKey: 'importWizard.presets.erpnextIndonesia',
      },
    ],
    fields: [
      {
        key: 'accountCode',
        labelKey: 'importWizard.fields.accountCode',
        required: true,
      },
      {
        key: 'name',
        labelKey: 'importWizard.fields.name',
        required: true,
      },
      {
        key: 'accountType',
        labelKey: 'importWizard.fields.accountType',
        required: true,
        options: ['ASSET', 'LIABILITY', 'EQUITY', 'REVENUE', 'EXPENSE'],
      },
      {
        key: 'normalBalance',
        labelKey: 'importWizard.fields.normalBalance',
        required: true,
        options: ['DEBIT', 'CREDIT'],
      },
      { key: 'parentCode', labelKey: 'importWizard.fields.parentCode' },
      { key: 'isHeader', labelKey: 'importWizard.fields.isHeader' },
      {
        key: 'isPermanent',
        labelKey: 'importWizard.fields.isPermanent',
      },
      { key: 'active', labelKey: 'importWizard.fields.active' },
    ],
  },
  {
    key: 'templates',
    labelKey: 'importWizard.types.templates',
    presets: [
      {
        key: 'default-templates',
        labelKey: 'importWizard.presets.templates',
      },
      {
        key: 'erpnext-templates',
        labelKey: 'importWizard.presets.erpnextTemplates',
      },
      {
        key: 'erpnext-id-templates',
        labelKey: 'importWizard.presets.erpnextIndonesiaTemplates',
      },
    ],
    fields: [
      {
        key: 'name',
        labelKey: 'importWizard.fields.templateName',
        required: true,
      },
      {
        key: 'category',
        labelKey: 'importWizard.fields.category',
        required: true,
        options: ['INCOME', 'EXPENSE', 'PAYMENT', 'RECEIPT', 'TRANSFER'],
      },
      {
        key: 'cashFlowCategory',
        labelKey: 'importWizard.fields.cashFlowCategory',
        options: ['OPERATING', 'INVESTING', 'FINANCING'],
      },
      {
        key: 'templateType',
        labelKey: 'importWizard.fields.templateType',
        options: ['SIMPLE', 'DETAILED'],
      },
      {
        key: 'description',
        labelKey: 'importWizard.fields.description',
      },
      {
        key: 'lineOrder',
        labelKey: 'importWizard.fields.lineOrder',
        required: true,
      },
      {
        key: 'position',
        labelKey: 'importWizard.fields.position',
        required: true,
        options: ['DEBIT', 'CREDIT'],
      },
      {
        key: 'formula',
        labelKey: 'importWizard.fields.formula',
        required: true,
      },
      {
        key: 'lineDescription',
        labelKey: 'importWizard.fields.lineDescription',
      },
      {
        key: 'accountCode',
        labelKey: 'importWizard.fields.lineAccountCode',
      },
      {
        key: 'accountHint',
        labelKey: 'importWizard.fields.accountHint',
      },
    ],
  },
]

export function findImportType(key: string): ImportTypeDef | undefined {
  return IMPORT_TYPES.find((type) => type.key === key)
}
