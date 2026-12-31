import { i18n } from '@/app/i18n'
import {
  formatDate,
  formatMoney,
  formatNumber,
} from '@/shared/format'
import type {
  GeneralLedgerReport,
  StatementReport,
  StatementRow,
  TrialBalanceReport,
} from './store'
import type {
  ReportCell,
  ReportColumn,
  ReportPhoneLayout,
  ReportRow,
} from './reportTypes'

function t(key: string) {
  return i18n.global.t(key)
}

function hasKey(key: string) {
  return i18n.global.te(key)
}

const REF_TYPE_KEYS: Record<string, string> = {
  TRANSACTION: 'reports.refTypeTransaction',
  MANUAL_JOURNAL: 'reports.refTypeManualJournal',
  INVOICE: 'reports.refTypeInvoice',
  BILL: 'reports.refTypeBill',
  CASHIER_SALE: 'reports.refTypeCashierSale',
  PRODUCTION_ORDER: 'reports.refTypeProductionOrder',
  INVOICE_PAYMENT: 'reports.refTypeInvoicePayment',
  BILL_PAYMENT: 'reports.refTypeBillPayment',
  INVENTORY_TRANSACTION: 'reports.refTypeInventoryTransaction',
  BANK_STATEMENT_ITEM: 'reports.refTypeBankStatementItem',
}

export function refTypeLabel(value: string | null | undefined) {
  if (!value) return ''
  const key = REF_TYPE_KEYS[value]
  return key && hasKey(key) ? t(key) : value
}

function emptyCell(opts: Partial<ReportCell> = {}): ReportCell {
  return { value: '', rawValue: null, ...opts }
}

function textCell(
  value: string | null | undefined,
  opts: Partial<ReportCell> = {},
): ReportCell {
  return { value: value ?? '', rawValue: value ?? '', ...opts }
}

function intCell(value: number | null | undefined): ReportCell {
  return {
    value: value == null ? '' : String(value),
    rawValue: value ?? null,
  }
}

function moneyCell(
  value: string | null | undefined,
  opts: Partial<ReportCell> = {},
): ReportCell {
  if (value === null || value === undefined || value === '') {
    return emptyCell({ ...opts, rawValue: null })
  }
  return {
    value: formatMoney(value),
    rawValue: value,
    ...opts,
  }
}

function periodLabel(period: { key: string; fromDate: string; toDate: string }) {
  if (period.key === 'period') {
    return `${formatDate(period.fromDate)} – ${formatDate(period.toDate)}`
  }
  return formatDate(period.toDate)
}

function accountLabel(code?: string | null, name?: string | null) {
  return [code, name].filter(Boolean).join(' — ')
}

function totalLabel(row: StatementRow): string {
  if (row.type === 'profit') return t('reports.totalProfit')
  if (row.type === 'provisional_profit') return t('reports.provisionalProfit')
  if (row.type === 'credit_total') return t('reports.totalCredit')
  if (row.type === 'earlier_profit') return t('reports.earlierProfit')
  if (row.type === 'total_grand') return t('reports.total')
  const keyByType: Record<string, string> = {
    REVENUE: 'reports.totalIncome',
    EXPENSE: 'reports.totalExpense',
    ASSET: 'reports.totalAsset',
    LIABILITY: 'reports.totalLiability',
    EQUITY: 'reports.totalEquity',
  }
  const key = row.accountType ? keyByType[row.accountType] : undefined
  return key ? t(key) : t('reports.total')
}

export function buildGeneralLedger(
  report: GeneralLedgerReport,
  options: { includeCancelled?: boolean } = {},
) {
  const columns: ReportColumn[] = [
    { key: 'index', label: '#', type: 'int', align: 'right', width: 64 },
    { key: 'account', label: t('reports.account'), type: 'text', width: 240 },
    { key: 'date', label: t('reports.date'), type: 'date', width: 120 },
    { key: 'debit', label: t('reports.debit'), type: 'currency', align: 'right', width: 128 },
    { key: 'credit', label: t('reports.credit'), type: 'currency', align: 'right', width: 128 },
    { key: 'balance', label: t('reports.balance'), type: 'currency', align: 'right', width: 128 },
    { key: 'refName', label: t('reports.refName'), type: 'text', width: 160 },
    { key: 'refType', label: t('reports.refType'), type: 'text', width: 160 },
  ]
  if (options.includeCancelled) {
    columns.push({
      key: 'cancelled',
      label: t('reports.cancelled'),
      type: 'text',
      width: 100,
    })
  }

  const rows: ReportRow[] = report.rows.map((row, index) => {
    const id = `gl-${index}`
    if (row.type === 'empty') {
      return {
        id,
        isEmpty: true,
        isSummary: true,
        cells: columns.map(() => emptyCell()),
      }
    }

    const isSummary = row.type !== 'entry'
    const italic = row.type === 'opening' || row.type === 'total'
    const bold = row.type === 'closing'

    let label = ''
    if (row.type === 'entry') {
      label = accountLabel(row.accountCode, row.accountName)
    } else if (row.type === 'opening') {
      label = row.groupLabel
        ? `${t('reports.opening')}: ${row.groupLabel}`
        : t('reports.opening')
    } else if (row.type === 'total') {
      label = row.groupLabel
        ? `${t('reports.total')} — ${row.groupLabel}`
        : t('reports.total')
    } else {
      label = t('reports.closing')
    }

    const cells: ReportCell[] = [
      intCell(row.type === 'entry' ? row.index : null),
      textCell(label, { italic, bold }),
      textCell(row.type === 'entry' && row.date ? formatDate(row.date) : '', {
        italic,
        bold,
      }),
      moneyCell(row.debit, { italic, bold }),
      moneyCell(row.credit, { italic, bold }),
      moneyCell(row.balance, { italic, bold }),
      textCell(row.type === 'entry' ? row.refName : '', { italic, bold }),
      textCell(
        row.type === 'entry' ? refTypeLabel(row.refType) : '',
        { italic, bold },
      ),
    ]
    if (options.includeCancelled) {
      cells.push(
        textCell(row.isCancelled ? t('reports.yes') : '', {
          italic,
          bold,
        }),
      )
    }
    return {
      id,
      cells,
      isSummary,
      transactionId: row.transactionId ?? null,
    }
  })

  const phoneLayout: ReportPhoneLayout = {
    type: 'entries',
    titleKey: 'account',
    dateKey: 'date',
    metaKeys: ['refName', 'refType'],
    debitKey: 'debit',
    creditKey: 'credit',
    balanceKey: 'balance',
  }

  return {
    columns,
    rows,
    phoneLayout,
    entryCount: report.entryCount,
  }
}

function statementColumns(
  report: StatementReport,
  includeTotal: boolean,
): ReportColumn[] {
  const columns: ReportColumn[] = [
    { key: 'account', label: t('reports.account'), type: 'text', width: 260 },
    ...report.periods.map((period) => ({
      key: period.key,
      label: periodLabel(period),
      type: 'currency' as const,
      align: 'right' as const,
      width: 144,
    })),
  ]
  if (includeTotal) {
    columns.push({
      key: 'total',
      label: t('reports.total'),
      type: 'currency',
      align: 'right',
      width: 144,
    })
  }
  return columns
}

function statementRows(
  report: StatementReport,
  columns: ReportColumn[],
): ReportRow[] {
  const keys = columns.map((column) => column.key)
  return report.rows.map((row, index) => {
    const id = `stmt-${index}`
    if (row.type === 'empty') {
      return {
        id,
        isEmpty: true,
        isSummary: true,
        cells: columns.map(() => emptyCell()),
      }
    }

    const isTotal = row.type !== 'account'
    const accountCell =
      row.type === 'account'
        ? textCell(accountLabel(row.accountCode, row.accountName), {
            indent: row.indent,
            bold: row.indent === 0,
          })
        : textCell(totalLabel(row), {
            bold: row.type === 'profit' || row.type === 'credit_total',
            italic: false,
          })

    const cells: ReportCell[] = [accountCell]
    keys.slice(1).forEach((key, valueIndex) => {
      const raw = row.values[valueIndex]
      const style: Partial<ReportCell> = {
        italic: row.type === 'total',
        bold:
          row.type === 'profit' ||
          row.type === 'credit_total' ||
          row.type === 'total_grand',
      }
      if (row.type === 'profit' && raw != null) {
        const amount = Number(raw)
        if (amount !== 0) {
          style.color = amount > 0 ? 'green' : 'red'
        }
      }
      cells.push(moneyCell(raw, style))
    })

    return {
      id,
      cells,
      level: row.indent,
      isGroup: row.type === 'account' && row.isGroup,
      isSummary: isTotal,
      isTotal,
    }
  })
}

function statementPhoneLayout(
  columns: ReportColumn[],
): ReportPhoneLayout {
  const valueColumns = columns
    .filter((column) => column.key !== 'account')
    .map((column) => ({ key: column.key, label: column.label, width: 112 }))
  const totalColumn = valueColumns.find((column) => column.key === 'total')
  const ordered = totalColumn
    ? [totalColumn, ...valueColumns.filter((column) => column.key !== 'total')]
    : valueColumns
  return {
    type: 'tree',
    labelKey: 'account',
    values: ordered,
    selectableColumns: ordered,
  }
}

export function buildProfitLossStatement(report: StatementReport) {
  const includeTotal = report.periods.length > 1
  const columns = statementColumns(report, includeTotal)
  const rows = statementRows(report, columns)
  const layout = statementPhoneLayout(columns)
  const phoneLayout: ReportPhoneLayout = {
    type: 'tree',
    labelKey: 'account',
    values: layout.type === 'tree' ? layout.values.slice(0, 1) : [],
    selectableColumns: layout.type === 'tree' ? layout.selectableColumns : [],
  }
  return { columns, rows, phoneLayout }
}

export function buildBalanceSheet(report: StatementReport) {
  const columns = statementColumns(report, false)
  const rows = statementRows(report, columns)
  return { columns, rows, phoneLayout: statementPhoneLayout(columns) }
}

export function buildTrialBalance(report: TrialBalanceReport) {
  const columns: ReportColumn[] = [
    { key: 'account', label: t('reports.account'), type: 'text', width: 260 },
    { key: 'openingDebit', label: t('reports.openingDebit'), type: 'currency', align: 'right', width: 120 },
    { key: 'openingCredit', label: t('reports.openingCredit'), type: 'currency', align: 'right', width: 120 },
    { key: 'debit', label: t('reports.debit'), type: 'currency', align: 'right', width: 120 },
    { key: 'credit', label: t('reports.credit'), type: 'currency', align: 'right', width: 120 },
    { key: 'closingDebit', label: t('reports.closingDebit'), type: 'currency', align: 'right', width: 120 },
    { key: 'closingCredit', label: t('reports.closingCredit'), type: 'currency', align: 'right', width: 120 },
  ]
  const rows: ReportRow[] = report.rows.map((row, index) => {
    const id = `tb-${index}`
    if (row.type === 'empty') {
      return {
        id,
        isEmpty: true,
        isSummary: true,
        cells: columns.map(() => emptyCell()),
      }
    }
    const isTotal = row.type !== 'account'
    const cells: ReportCell[] = [
      row.type === 'account'
        ? textCell(accountLabel(row.accountCode, row.accountName), {
            indent: row.indent,
            bold: row.indent === 0,
          })
        : textCell(totalLabel(row), {
            bold: row.type === 'total_grand',
            italic: row.type === 'total' || row.type === 'earlier_profit',
          }),
      ...row.values.map((value) =>
        moneyCell(value, {
          bold: row.type === 'total_grand',
          italic: row.type === 'total' || row.type === 'earlier_profit',
        }),
      ),
    ]
    return {
      id,
      cells,
      level: row.indent,
      isGroup: row.type === 'account' && row.isGroup,
      isSummary: isTotal,
      isTotal,
    }
  })
  const phoneLayout: ReportPhoneLayout = {
    type: 'tree',
    labelKey: 'account',
    values: [
      { key: 'closingDebit', label: t('reports.closingDebit'), width: 100 },
      { key: 'closingCredit', label: t('reports.closingCredit'), width: 100 },
    ],
    scroll: true,
  }
  return { columns, rows, phoneLayout }
}

export function formatReportCount(value: number) {
  return formatNumber(value)
}
