import {
  ColumnWidths,
  getFont,
  measureText,
} from '@/shared/components/columnWidths'
import type { ReportColumn, ReportRow } from './reportTypes'

export class ReportColumnWidths extends ColumnWidths {
  private remSize = parseFloat(
    getComputedStyle(document.documentElement).fontSize,
  )

  constructor(reportName: string) {
    super(`minimals:report-column-widths:${reportName}`)
  }

  get(column: ReportColumn) {
    const fallback = Math.max(column.width ?? 128, 48)
    return this.widths[column.key] ?? fallback * this.remSize / 16
  }

  fit(
    column: ReportColumn,
    index: number,
    rows: ReportRow[],
    header: HTMLElement,
    body: HTMLElement,
  ) {
    const context = document.createElement('canvas').getContext('2d')
    if (!context) return
    const style = getComputedStyle(header)
    const bodyStyle = getComputedStyle(body)
    const padding =
      parseFloat(style.paddingLeft) + parseFloat(style.paddingRight)
    context.font = getFont(style)
    let width = measureText(context, column.label, style)
    for (const row of rows) {
      const cell = row.cells[index]
      if (!cell) continue
      const { fontSize, fontFamily, fontStyle, fontWeight } = bodyStyle
      const weight = cell.bold ? '700' : row.isGroup ? '600' : fontWeight
      const slant = cell.italic ? 'italic' : fontStyle
      context.font = `${slant} ${weight} ${fontSize} ${fontFamily}`
      const indent = (cell.indent ?? 0) * 2 * this.remSize
      width = Math.max(
        width,
        measureText(context, cell.value, bodyStyle) + indent,
      )
    }
    this.set(column.key, Math.ceil(width + padding + 2), true)
  }
}
