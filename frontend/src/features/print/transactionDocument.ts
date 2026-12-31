import { i18n } from '@/app/i18n'
import { brand } from '@/shared/brand'
import {
  formatDate,
  formatMoney,
  formatMoneyInCurrency,
  getBaseCurrencyCode,
} from '@/shared/format'
import { escapeHtml } from '@/shared/print/document'
import type { TransactionDetail } from '@/features/transactions/store'

export interface PrintCompany {
  companyName?: string | null
  address?: string | null
  phone?: string | null
  email?: string | null
}

function t(key: string): string {
  return i18n.global.t(key)
}

function statusLabel(status: string): string {
  const map: Record<string, string> = {
    DRAFT: t('transactions.status.draft'),
    POSTED: t('transactions.status.posted'),
    VOID: t('transactions.status.void'),
  }
  return map[status] ?? status
}

function statusTone(status: string): string {
  if (status === 'POSTED') return 'green'
  if (status === 'VOID') return 'red'
  return 'gray'
}

function metaRow(label: string, value: string): string {
  if (!value) return ''
  return `<tr><td class="label">${escapeHtml(label)}</td><td>${escapeHtml(value)}</td></tr>`
}

export function buildTransactionPrintBody(
  detail: TransactionDetail,
  company: PrintCompany | null,
  logoUrl?: string,
): string {
  const companyName = (company?.companyName || brand.name).trim()
  const address = (company?.address ?? '').trim()
  const phone = (company?.phone ?? '').trim()
  const email = (company?.email ?? '').trim()

  const contactLines = [
    address,
    [phone, email].filter(Boolean).join(' · '),
  ].filter(Boolean)

  const logo = logoUrl
    ? `<img class="voucher-logo" src="${escapeHtml(logoUrl)}" alt="${escapeHtml(companyName)}" />`
    : ''

  const docTitle = detail.templateId
    ? t('print.documentTitle')
    : t('transactions.manual.manualJournal')

  const number = detail.transactionNumber || t('transactions.detail.draftNumber')

  const baseCurrency = getBaseCurrencyCode()
  const foreign =
    !!detail.currencyCode && detail.currencyCode !== baseCurrency
  const meta = [
    metaRow(t('transactions.form.date'), formatDate(detail.transactionDate)),
    metaRow(
      t('transactions.form.template'),
      detail.templateName || t('transactions.manual.manualJournal'),
    ),
    metaRow(t('transactions.detail.reference'), detail.referenceNumber ?? ''),
    metaRow(t('transactions.list.status'), statusLabel(detail.status)),
    metaRow(t('transactions.form.description'), detail.description),
    metaRow(
      t('transactions.form.amount'),
      formatMoneyInCurrency(detail.amount, detail.currencyCode),
    ),
    ...(foreign
      ? [
          metaRow(
            t('transactions.form.currency'),
            `${detail.currencyCode} (1 ${detail.currencyCode} = ${detail.exchangeRate} ${baseCurrency})`,
          ),
          metaRow(
            t('transactions.form.baseAmount'),
            formatMoney(detail.baseAmount),
          ),
        ]
      : []),
  ].join('')

  const rows = detail.entries
    .map((entry, index) => {
      const account = [entry.accountCode, entry.accountName]
        .filter(Boolean)
        .join(' — ')
      const reversal = entry.isReversal
        ? `<span class="sub">${escapeHtml(t('transactions.detail.reversal'))}</span>`
        : ''
      return `<tr>
        <td class="index">${index + 1}</td>
        <td class="account">${escapeHtml(account)}${reversal}</td>
        <td class="num">${escapeHtml(formatMoney(entry.debitAmount))}</td>
        <td class="num">${escapeHtml(formatMoney(entry.creditAmount))}</td>
      </tr>`
    })
    .join('')

  const entries =
    detail.entries.length > 0
      ? `<table class="entries">
          <thead>
            <tr>
              <th class="index">#</th>
              <th>${escapeHtml(t('transactions.form.account'))}</th>
              <th class="num">${escapeHtml(t('transactions.manual.debit'))}</th>
              <th class="num">${escapeHtml(t('transactions.manual.credit'))}</th>
            </tr>
          </thead>
          <tbody>${rows}</tbody>
          <tfoot>
            <tr>
              <td colspan="2">${escapeHtml(t('print.total'))}${foreign ? ` (${escapeHtml(baseCurrency)})` : ''}</td>
              <td class="num">${escapeHtml(formatMoney(detail.totalDebit))}</td>
              <td class="num">${escapeHtml(formatMoney(detail.totalCredit))}</td>
            </tr>
          </tfoot>
        </table>`
      : `<table class="entries">
          <thead>
            <tr>
              <th class="index">#</th>
              <th>${escapeHtml(t('transactions.form.account'))}</th>
              <th class="num">${escapeHtml(t('transactions.manual.debit'))}</th>
              <th class="num">${escapeHtml(t('transactions.manual.credit'))}</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td colspan="4" class="muted">${escapeHtml(t('transactions.detail.noJournalEntries'))}</td>
            </tr>
          </tbody>
        </table>`

  const notes = detail.notes?.trim()
    ? `<div class="notes"><div class="muted small">${escapeHtml(t('transactions.form.notes'))}</div>${escapeHtml(detail.notes.trim())}</div>`
    : ''

  const voidInfo =
    detail.status === 'VOID'
      ? `<div class="void-box">
          <strong>${escapeHtml(t('transactions.status.void'))}</strong> — ${escapeHtml(detail.voidReason ?? '')}
          ${detail.voidNotes ? ` — ${escapeHtml(detail.voidNotes)}` : ''}
        </div>`
      : ''

  return `<div class="voucher">
    <div class="voucher-head">
      <div class="voucher-brand">
        ${logo}
        <div>
          <div class="company-name">${escapeHtml(companyName)}</div>
          ${contactLines
            .map((line) => `<div class="muted small">${escapeHtml(line)}</div>`)
            .join('')}
        </div>
      </div>
      <div class="doc-head">
        <div class="doc-title">${escapeHtml(docTitle)}</div>
        <div class="doc-number">${escapeHtml(number)}</div>
        <span class="badge" data-tone="${statusTone(detail.status)}">${escapeHtml(statusLabel(detail.status))}</span>
      </div>
    </div>
    <table class="meta-table"><tbody>${meta}</tbody></table>
    ${entries}
    ${notes}
    ${voidInfo}
    <div class="footer">
      <span>${escapeHtml(companyName)}</span>
      <span>${escapeHtml(number)}</span>
    </div>
  </div>`
}
