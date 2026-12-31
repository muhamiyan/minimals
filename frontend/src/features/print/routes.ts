import type { RouteRecordRaw } from 'vue-router'

export const printRoutes: RouteRecordRaw[] = [
  {
    path: '/print/transaction/:id',
    name: 'TransactionPrint',
    component: () => import('./views/PrintView.vue'),
    meta: {
      requiresAuth: true,
      pushed: true,
      title: 'Print view',
      description: 'Print preview for a transaction voucher.',
    },
  },
]
