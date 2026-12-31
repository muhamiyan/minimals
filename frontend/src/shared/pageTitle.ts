import { watchEffect } from 'vue'

import { brand } from './brand'

export function usePageTitle(
  label: () => string | null | undefined,
  description?: () => string | null | undefined,
): void {
  watchEffect(() => {
    const value = label()
    if (value) document.title = `${value} · ${brand.name}`
    const desc = description?.()
    if (desc) {
      let tag = document.querySelector<HTMLMetaElement>(
        'meta[name="description"]',
      )
      if (!tag) {
        tag = document.createElement('meta')
        tag.name = 'description'
        document.head.appendChild(tag)
      }
      tag.content = desc
    }
  })
}
