import type { RouteRecordRaw } from 'vue-router'

export const coaRoutes: RouteRecordRaw[] = [
  {
    path: '/accounts',
    name: 'Accounts',
    component: () => import('./views/AccountsPage.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      title: 'Accounts',
      description: 'Chart of accounts with balances and details.',
    },
  },
  {
    path: '/accounts/new',
    name: 'AccountNew',
    component: () => import('./views/AccountFormView.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      pushed: true,
      title: 'New account',
      description: 'Create a chart of accounts entry.',
    },
  },
  {
    path: '/accounts/:id/edit',
    name: 'AccountEdit',
    component: () => import('./views/AccountFormView.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      pushed: true,
      title: 'Edit account',
      description: 'Update a chart of accounts entry.',
    },
  },
]
