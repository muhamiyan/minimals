import { inject, provide, type InjectionKey } from 'vue'

import type { ShellSearchProvider } from './types'

const shellSearchKey: InjectionKey<ShellSearchProvider> = Symbol('shellSearch')

/** The host shell provides what the header palette can search. */
export function provideShellSearch(provider: ShellSearchProvider): void {
  provide(shellSearchKey, provider)
}

export function useShellSearchProvider(): ShellSearchProvider | undefined {
  return inject(shellSearchKey, undefined)
}
