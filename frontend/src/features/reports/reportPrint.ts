import { i18n } from '@/app/i18n'
import { brand } from '@/shared/brand'
import { formatDateTime } from '@/shared/format'
import {
  escapeHtml,
  type PageSize,
} from '@/shared/print/document'
import type { ReportColumn, ReportRow } from './reportTypes'

export const A4_LANDSCAPE: PageSize = { width: 29.7, height: 21 }

export interface ReportPrintCompany {
  companyName?: string | null
  address?: string | null
  phone?: string | null
  email?: string | null
}

export function buildReportPrintDocument(
  title: string,
  period: string,
  columns: ReportColumn[],
  rows: ReportRow[],
  company: ReportPrintCompany | null,
  logoUrl?: string,
  size: PageSize = A4_LANDSCAPE,
): string {
  const t = i18n.global.t
  const companyName = (company?.companyName || brand.name).trim()
  const contact = [
    company?.address,
    [company?.phone, company?.email].filter(Boolean).join(' · '),
  ]
    .filter(Boolean)
    .map((line) => `<div>${escapeHtml(line)}</div>`)
    .join('')
  const logo = logoUrl
    ? `<img class="logo" src="${escapeHtml(logoUrl)}" alt="${escapeHtml(companyName)}" />`
    : ''
  const headerCells = columns
    .map(
      (column) =>
        `<th class="${column.align === 'right' || column.type === 'currency' || column.type === 'int' || column.type === 'number' ? 'right' : ''}">${escapeHtml(column.label)}</th>`,
    )
    .join('')
  const bodyRows = rows
    .filter((row) => !row.isEmpty)
    .map((row) => {
      const cells = row.cells
        .map((cell, index) => {
          const column = columns[index]
          const isNumeric = column?.type === 'currency' || column?.type === 'int' || column?.type === 'number'
          const style = [
            isNumeric ? 'right' : '',
            cell.bold ? 'bold' : '',
            cell.italic ? 'italic' : '',
            cell.color === 'red' ? 'red' : '',
            cell.color === 'green' ? 'green' : '',
          ]
            .filter(Boolean)
            .join(' ')
          const pad = cell.indent ? `padding-left:${cell.indent * 4 + 2}mm;` : ''
          return `<td class="${style}" style="${pad}">${escapeHtml(cell.value)}</td>`
        })
        .join('')
      return `<tr>${cells}</tr>`
    })
    .join('')
  const { width, height } = size
  return `<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<title>${escapeHtml(title)}</title>
<style>
  @page { size: ${width}cm ${height}cm; margin: 0; }
  html, body { margin: 0; padding: 0; }
  * { box-sizing: border-box; }
  body {
    width: ${width}cm;
    min-height: ${height}cm;
    padding: 10mm;
    background: #fff;
    color: #1f272e;
    font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
    font-size: 8pt;
    line-height: 1.35;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }
  .head { display: flex; justify-content: space-between; gap: 8mm; padding-bottom: 4mm; border-bottom: 1px solid #d3d8de; }
  .brand { display: flex; gap: 3mm; align-items: flex-start; }
  .logo { width: 10mm; height: 10mm; object-fit: contain; }
  .company { font-size: 10pt; font-weight: 600; }
  .muted { color: #687178; font-size: 7.5pt; }
  .doc { text-align: right; }
  .doc-title { font-size: 11pt; font-weight: 600; text-transform: uppercase; letter-spacing: .03em; }
  table { width: 100%; margin-top: 4mm; border-collapse: collapse; }
  th { padding: 1.5mm 1.5mm; border-bottom: 1px solid #9ea6ae; font-size: 7pt; text-transform: uppercase; letter-spacing: .02em; color: #525c66; text-align: left; }
  td { padding: 1.3mm 1.5mm; border-bottom: 1px solid #e4e7eb; vertical-align: top; }
  th.right, td.right { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
  td.bold { font-weight: 600; color: #10161d; }
  td.italic { font-style: italic; }
  td.red { color: #a52a2a; }
  td.green { color: #1c6b39; }
  .footer { margin-top: 6mm; padding-top: 2mm; border-top: 1px solid #e4e7eb; font-size: 7pt; color: #8a929a; display: flex; justify-content: space-between; }
</style>
</head>
<body>
  <div class="head">
    <div class="brand">${logo}<div><div class="company">${escapeHtml(companyName)}</div><div class="muted">${contact}</div></div></div>
    <div class="doc"><div class="doc-title">${escapeHtml(title)}</div><div class="muted">${escapeHtml(period)}</div></div>
  </div>
  <table>
    <thead><tr>${headerCells}</tr></thead>
    <tbody>${bodyRows}</tbody>
  </table>
  <div class="footer"><span>${escapeHtml(t('reports.printedFrom'))} ${escapeHtml(brand.name)}</span><span>${escapeHtml(formatDateTime(new Date().toISOString()))}</span></div>
</body>
</html>`
}
