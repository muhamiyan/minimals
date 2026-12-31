/**
 * Declarations for the frappe-ui experimental entry point, used by the shell
 * search palette. frappe-ui ships that barrel as TypeScript source with stale
 * `@ts-expect-error` comments, which this project's vue-tsc reports as errors,
 * so the import is typed here instead: tsconfig maps the specifier to this file
 * for the type-checker only, and Vite still bundles the real module.
 */
export const Accordion: any
export type AccordionItem = { value: string; title: string }
export const CommandPalette: any
export const CommandPaletteEmpty: any
export const CommandPaletteFooter: any
export const CommandPaletteGroup: any
export const CommandPaletteInput: any
export const CommandPaletteItem: any
export const CommandPaletteList: any
export type CommandPaletteValue = unknown
