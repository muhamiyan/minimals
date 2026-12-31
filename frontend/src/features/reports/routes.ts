import type { RouteRecordRaw } from 'vue-router'

export const reportsRoutes: RouteRecordRaw[] = [
  {
    path: '/reports',
    redirect: '/reports/general-ledger',
    meta: { requiresAuth: true, requiresAdmin: true },
  },
  {
    path: '/reports/general-ledger',
    name: 'ReportGeneralLedger',
    component: () => import('./views/GeneralLedgerView.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      scroll: false,
      title: 'General Ledger',
      description: 'Detailed general ledger with opening, entries and closing balances.',
    },
  },
  {
    path: '/reports/profit-loss',
    name: 'ReportProfitLoss',
    component: () => import('./views/ProfitLossView.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      scroll: false,
      title: 'Profit and Loss',
      description: 'Multi-period profit and loss statement.',
    },
  },
  {
    path: '/reports/balance-sheet',
    name: 'ReportBalanceSheet',
    component: () => import('./views/BalanceSheetView.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      scroll: false,
      title: 'Balance Sheet',
      description: 'Assets, liabilities and equity by period.',
    },
  },
  {
    path: '/reports/trial-balance',
    name: 'ReportTrialBalance',
    component: () => import('./views/TrialBalanceView.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      scroll: false,
      title: 'Trial Balance',
      description: 'Opening, period movement and closing balances per account.',
    },
  },
  {
    path: '/report-print/:report',
    name: 'ReportPrint',
    component: () => import('./views/ReportPrintView.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      pushed: true,
      title: 'Print Report',
      description: 'Print preview for an accounting report.',
    },
  },
]
