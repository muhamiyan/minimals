import 'vue-router'

declare module 'vue-router' {
  interface RouteMeta {
    requiresAuth?: boolean
    requiresAdmin?: boolean
    guestOnly?: boolean
    scroll?: boolean
    fullscreen?: boolean
    /** Phones show a back button instead of the menu. */
    pushed?: boolean
    title?: string
    description?: string
  }
}
