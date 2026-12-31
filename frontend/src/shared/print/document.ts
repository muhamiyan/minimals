export interface PageSize {
  width: number
  height: number
}

export const A4: PageSize = { width: 21, height: 29.7 }

export function escapeHtml(value: unknown): string {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

export function constructPrintDocument(
  title: string,
  body: string,
  size: PageSize = A4,
): string {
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
    padding: 12mm;
    background: #fff;
    color: #1f272e;
    font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
    font-size: 10pt;
    line-height: 1.45;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }
  .voucher-head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 12mm;
    padding-bottom: 6mm;
    border-bottom: 1px solid #d3d8de;
  }
  .voucher-brand {
    display: flex;
    align-items: flex-start;
    gap: 3mm;
    min-width: 0;
  }
  .voucher-logo {
    width: 12mm;
    height: 12mm;
    object-fit: contain;
    flex-shrink: 0;
  }
  .company-name {
    font-size: 13pt;
    font-weight: 600;
    color: #10161d;
  }
  .doc-head {
    text-align: right;
    flex-shrink: 0;
  }
  .doc-title {
    font-size: 13pt;
    font-weight: 600;
    letter-spacing: 0.02em;
    text-transform: uppercase;
    color: #10161d;
  }
  .doc-number {
    margin-top: 1mm;
    font-size: 10pt;
    font-variant-numeric: tabular-nums;
    color: #525c66;
  }
  .badge {
    display: inline-block;
    margin-top: 2mm;
    padding: 0.6mm 2.5mm;
    border-radius: 99px;
    background: #eef0f2;
    color: #3c4650;
    font-size: 8.5pt;
    font-weight: 500;
  }
  .badge[data-tone="green"] { background: #e3f5e9; color: #1c6b39; }
  .badge[data-tone="red"] { background: #fdeaea; color: #a52a2a; }
  .muted { color: #687178; }
  .small { font-size: 8.5pt; }
  .meta-table {
    width: 100%;
    margin-top: 5mm;
    border-collapse: collapse;
  }
  .meta-table td {
    padding: 1mm 0;
    vertical-align: top;
    font-size: 9.5pt;
  }
  .meta-table td.label {
    width: 32mm;
    color: #687178;
  }
  .entries {
    width: 100%;
    margin-top: 6mm;
    border-collapse: collapse;
  }
  .entries th {
    padding: 2mm 2.5mm;
    border-bottom: 1px solid #b9c0c7;
    font-size: 8.5pt;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    color: #525c66;
    text-align: left;
  }
  .entries td {
    padding: 2mm 2.5mm;
    border-bottom: 1px solid #e4e7eb;
    font-size: 9.5pt;
    vertical-align: top;
  }
  .entries .num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
  .entries tfoot td {
    border-top: 1.5px solid #687178;
    border-bottom: none;
    font-weight: 600;
    color: #10161d;
  }
  .entries .index { width: 8mm; color: #687178; }
  .entries .account { min-width: 0; }
  .entries .sub { display: block; font-size: 8.5pt; color: #687178; }
  .notes {
    margin-top: 6mm;
    padding-top: 4mm;
    border-top: 1px solid #e4e7eb;
    font-size: 9.5pt;
    white-space: pre-wrap;
  }
  .void-box {
    margin-top: 5mm;
    padding: 3mm 4mm;
    border: 1px solid #f0c2c2;
    border-radius: 2mm;
    background: #fdf3f3;
    color: #8d2323;
    font-size: 9pt;
  }
  .footer {
    margin-top: 10mm;
    padding-top: 3mm;
    border-top: 1px solid #e4e7eb;
    font-size: 8pt;
    color: #8a929a;
    display: flex;
    justify-content: space-between;
    gap: 4mm;
  }
</style>
</head>
<body>${body}</body>
</html>`
}
