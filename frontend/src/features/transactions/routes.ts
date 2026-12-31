import type { RouteRecordRaw } from 'vue-router'

export const transactionsRoutes: RouteRecordRaw[] = [
  {
    path: '/transactions',
    name: 'Transactions',
    component: () => import('./views/TransactionsPage.vue'),
    meta: {
      requiresAuth: true,
      title: 'Transactions',
      description: 'Financial transactions on record.',
    },
  },
  {
    path: '/transactions/new',
    name: 'TransactionNew',
    component: () => import('./views/TransactionFormView.vue'),
    meta: {
      requiresAuth: true,
      pushed: true,
      title: 'New transaction',
      description: 'Create a transaction from a journal template.',
    },
  },
  {
    path: '/transactions/:id',
    name: 'TransactionDetail',
    component: () => import('./views/TransactionDetailView.vue'),
    meta: {
      requiresAuth: true,
      pushed: true,
      scroll: false,
      title: 'Transaction',
      description: 'Transaction detail: journal lines and attachments.',
    },
  },
  {
    path: '/transactions/:id/edit',
    name: 'TransactionEdit',
    component: () => import('./views/TransactionFormView.vue'),
    meta: {
      requiresAuth: true,
      pushed: true,
      title: 'Edit transaction',
      description: 'Update a draft transaction.',
    },
  },
  {
    path: '/journals',
    name: 'Journals',
    component: () => import('./views/JournalsPage.vue'),
    meta: {
      requiresAuth: true,
      title: 'Journals',
      description: 'Journal book: every debit and credit entry.',
    },
  },
  {
    path: '/journals/manual/new',
    name: 'ManualJournalNew',
    component: () => import('./views/ManualJournalFormView.vue'),
    meta: {
      requiresAuth: true,
      pushed: true,
      title: 'New manual journal',
      description: 'Record a manual journal entry.',
    },
  },
  {
    path: '/journals/manual/:id/edit',
    name: 'ManualJournalEdit',
    component: () => import('./views/ManualJournalFormView.vue'),
    meta: {
      requiresAuth: true,
      pushed: true,
      title: 'Edit manual journal',
      description: 'Update a manual journal draft.',
    },
  },
  {
    path: '/journals/gl/:accountId',
    name: 'AccountGl',
    component: () => import('./views/GlView.vue'),
    meta: {
      requiresAuth: true,
      pushed: true,
      title: 'General ledger',
      description: 'General ledger per account: movements and running balance.',
    },
  },
]

