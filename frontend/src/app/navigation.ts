import type { RouteDestination } from 'frappe-ui'

export interface NavItem {
  key: string
  labelKey: string
  mobileLabelKey?: string
  icon: string
  route: RouteDestination
  /** Child route names that also mark this item active (e.g. detail pages). */
  activeNames?: string[]
  requireAdmin?: boolean
  mobile?: boolean
  /** Nested submenu rows shown under this item's section label. */
  children?: NavItem[]
}

export interface MenuPreference {
  order: string[]
  hidden: string[]
}

const REPORT_ITEMS: NavItem[] = [
  {
    key: 'ReportGeneralLedger',
    labelKey: 'reports.generalLedger',
    icon: 'lucide-chart-column',
    route: { name: 'ReportGeneralLedger' },
    requireAdmin: true,
  },
  {
    key: 'ReportProfitLoss',
    labelKey: 'reports.profitLoss',
    icon: 'lucide-activity',
    route: { name: 'ReportProfitLoss' },
    requireAdmin: true,
  },
  {
    key: 'ReportBalanceSheet',
    labelKey: 'reports.balanceSheet',
    icon: 'lucide-chart-pie',
    route: { name: 'ReportBalanceSheet' },
    requireAdmin: true,
  },
  {
    key: 'ReportTrialBalance',
    labelKey: 'reports.trialBalance',
    icon: 'lucide-scale',
    route: { name: 'ReportTrialBalance' },
    requireAdmin: true,
  },
]

const NAV_ITEMS: NavItem[] = [
  {
    key: 'GetStarted',
    labelKey: 'nav.getStarted',
    icon: 'lucide-rocket',
    route: { name: 'GetStarted' },
    requireAdmin: true,
  },
  {
    key: 'Dashboard',
    labelKey: 'nav.dashboard',
    mobileLabelKey: 'nav.home',
    mobile: true,
    icon: 'lucide-house',
    route: { name: 'Dashboard' },
  },
  {
    key: 'Common',
    labelKey: 'nav.common',
    icon: 'lucide-users',
    route: { name: 'Users' },
    children: [
      {
        key: 'Users',
        labelKey: 'nav.users',
        icon: 'lucide-users',
        route: { name: 'Users' },
        activeNames: ['UserDetail'],
        requireAdmin: true,
      },
    ],
  },
  {
    key: 'Accounting',
    labelKey: 'nav.accounting',
    mobile: true,
    icon: 'lucide-calculator',
    route: { name: 'Accounts' },
    children: [
      {
        key: 'Accounts',
        labelKey: 'nav.accounts',
        icon: 'lucide-landmark',
        route: { name: 'Accounts' },
        activeNames: ['AccountNew', 'AccountEdit'],
        requireAdmin: true,
      },
      {
        key: 'Templates',
        labelKey: 'nav.templates',
        mobileLabelKey: 'nav.templatesShort',
        icon: 'lucide-book-open-text',
        route: { name: 'Templates' },
        activeNames: ['TemplateNew', 'TemplateEdit'],
        requireAdmin: true,
      },
      {
        key: 'Transactions',
        labelKey: 'nav.transactions',
        icon: 'lucide-receipt-text',
        route: { name: 'Transactions' },
        activeNames: ['TransactionNew', 'TransactionDetail', 'TransactionEdit'],
      },
      {
        key: 'Journals',
        labelKey: 'nav.journals',
        icon: 'lucide-book-open',
        route: { name: 'Journals' },
        activeNames: ['ManualJournalNew', 'ManualJournalEdit', 'AccountGl'],
      },
    ],
  },
  {
    key: 'Reports',
    labelKey: 'nav.accountingReports',
    mobileLabelKey: 'nav.reportsShort',
    mobile: true,
    icon: 'lucide-chart-no-axes-combined',
    route: { name: 'ReportGeneralLedger' },
    requireAdmin: true,
    children: REPORT_ITEMS,
  },
  {
    key: 'Setup',
    labelKey: 'nav.setup',
    icon: 'lucide-settings',
    route: { name: 'CompanySettings' },
    children: [
      {
        key: 'CompanySettings',
        labelKey: 'nav.company',
        icon: 'lucide-building-2',
        route: { name: 'CompanySettings' },
        requireAdmin: true,
      },
      {
        key: 'FiscalPeriods',
        labelKey: 'nav.fiscalPeriods',
        icon: 'lucide-calendar-range',
        route: { name: 'FiscalPeriods' },
        activeNames: ['FiscalPeriodNew', 'FiscalPeriodEdit'],
        requireAdmin: true,
      },
      {
        key: 'ImportWizard',
        labelKey: 'nav.importWizard',
        icon: 'lucide-file-up',
        route: { name: 'ImportWizard' },
        requireAdmin: true,
      },
    ],
  },
]

export function orderedNavItems(order: string[]): NavItem[] {
  const remaining = new Map(NAV_ITEMS.map((item) => [item.key, item]))
  const ordered: NavItem[] = []

  for (const key of order) {
    const item = remaining.get(key)
    if (!item) continue
    ordered.push(item)
    remaining.delete(key)
  }

  for (const item of NAV_ITEMS) {
    if (remaining.has(item.key)) ordered.push(item)
  }

  return ordered
}

const MAX_MOBILE_NAV_ITEMS = 3

export function mobileNavItems(items: NavItem[]): NavItem[] {
  return items
    .filter((item) => item.mobile === true)
    .slice(0, MAX_MOBILE_NAV_ITEMS)
}

export function visibleNavItems(order: string[], hidden: string[]): NavItem[] {
  const hiddenKeys = new Set(hidden)
  return orderedNavItems(order).filter((item) => !hiddenKeys.has(item.key))
}

