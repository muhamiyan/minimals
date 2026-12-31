import type { RouteRecordRaw } from 'vue-router'

export const importRoutes: RouteRecordRaw[] = [
  {
    path: '/import-wizard',
    name: 'ImportWizard',
    component: () => import('./views/ImportWizardView.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      title: 'Import Wizard',
      description: 'Bulk import chart of accounts and journal templates.',
    },
  },
]
