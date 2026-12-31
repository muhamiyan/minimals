import type { RouteRecordRaw } from 'vue-router'

export const templatesRoutes: RouteRecordRaw[] = [
  {
    path: '/templates',
    name: 'Templates',
    component: () => import('./views/TemplatesPage.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      title: 'Journal templates',
      description: 'Reusable journal templates for fast bookkeeping.',
    },
  },
  {
    path: '/templates/new',
    name: 'TemplateNew',
    component: () => import('./views/TemplateFormView.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      pushed: true,
      title: 'New journal template',
      description: 'Create a journal template with its lines.',
    },
  },
  {
    path: '/templates/:id/edit',
    name: 'TemplateEdit',
    component: () => import('./views/TemplateFormView.vue'),
    meta: {
      requiresAuth: true,
      requiresAdmin: true,
      pushed: true,
      title: 'Edit journal template',
      description: 'Update a journal template and its lines.',
    },
  },
]
