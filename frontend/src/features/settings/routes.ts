import type { RouteRecordRaw } from 'vue-router'

export const settingsRoutes: RouteRecordRaw[] = [
  {
    path: '/settings/fiscal-periods',
    name: 'FiscalPeriods',
    component: () => import('./views/FiscalPeriodsPage.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      title: 'Fiscal periods',
      description: 'Manage fiscal periods and close accounting periods.',
    },
  },
  {
    path: '/settings/fiscal-periods/new',
    name: 'FiscalPeriodNew',
    component: () => import('./views/FiscalPeriodFormView.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      pushed: true,
      title: 'New fiscal period',
      description: 'Create a fiscal period.',
    },
  },
  {
    path: '/settings/fiscal-periods/:id/edit',
    name: 'FiscalPeriodEdit',
    component: () => import('./views/FiscalPeriodFormView.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      pushed: true,
      title: 'Edit fiscal period',
      description: 'Update a fiscal period.',
    },
  },
  {
    path: '/settings/company',
    name: 'CompanySettings',
    component: () => import('./views/CompanyPage.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      title: 'Company',
      description: 'Company profile and accounting bridge accounts.',
    },
  },
  {
    path: '/get-started',
    name: 'GetStarted',
    component: () => import('./views/WorkspaceSetupPage.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      title: 'Get started',
      description:
        'Set up your workspace: company, fiscal periods, default chart of accounts, and users.',
    },
  },
]
