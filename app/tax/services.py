"""Tax domain service — populate and report PPN details."""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from app.company.money import (
    get_money_config,
    quantize_journal,
    quantize_money,
)
from app.company.repositories import CompanyRepository
from app.tax.models import TaxTransactionDetail
from app.tax.repositories import TaxDetailRepository
from framework.base.service import ServiceBase
from framework.extensions import db
from framework.logging import get_logger

ZERO = Decimal("0")
_log = get_logger(__name__)


def _money(value: Decimal) -> Decimal:
    return quantize_money(value)


def _to_base(transaction, value: Decimal | None) -> Decimal:
    base_currency = get_money_config().currency_code
    currency = (
        getattr(transaction, "currency_code", None) or base_currency
    ).strip().upper()
    rate = Decimal("1")
    if currency != base_currency:
        rate = getattr(transaction, "exchange_rate", None) or Decimal("1")
    return quantize_journal((value or ZERO) * rate)


class TaxDetailService(ServiceBase[TaxDetailRepository]):
    repository_class = TaxDetailRepository

    def __init__(
        self,
        repo: TaxDetailRepository | None = None,
        company: CompanyRepository | None = None,
    ):
        super().__init__(repo)
        self._company = company or CompanyRepository()

    def generate_for_transaction(
        self, transaction, entries: list
    ) -> None:
        config = self._company.find_singleton()
        if config is None:
            return
        output_id = config.output_tax_account_id
        input_id = config.input_tax_account_id
        if not output_id and not input_id:
            return
        self._repo.delete_for_transaction(transaction.id)
        grouped: dict[tuple[str, str], Decimal] = {}
        for entry in entries:
            if output_id and entry.account_id == output_id:
                tax = _money(
                    (entry.credit_amount or ZERO)
                    - (entry.debit_amount or ZERO)
                )
                if tax != ZERO:
                    key = ("PPN_OUTPUT", output_id)
                    grouped[key] = grouped.get(key, ZERO) + tax
            if input_id and entry.account_id == input_id:
                tax = _money(
                    (entry.debit_amount or ZERO)
                    - (entry.credit_amount or ZERO)
                )
                if tax != ZERO:
                    key = ("PPN_INPUT", input_id)
                    grouped[key] = grouped.get(key, ZERO) + tax
        if not grouped:
            return
        amount = _to_base(transaction, transaction.amount or ZERO)
        positive = [
            (key, tax)
            for key, tax in grouped.items()
            if tax > ZERO
        ]
        negative = [
            (key, tax)
            for key, tax in grouped.items()
            if tax < ZERO
        ]
        positive_total = sum(
            (tax for _key, tax in positive), ZERO
        )
        negative_total = sum(
            (-tax for _key, tax in negative), ZERO
        )
        # Invoice/bill vouchers carry the taxable-only base in a
        # variable because the header amount also contains exempt
        # lines on the same account. Manual journals fall back to
        # gross amount minus tax.
        variable_base = None
        for variable in getattr(transaction, "variables", []) or []:
            if variable.variable_name == "taxBaseAmount":
                variable_base = _to_base(
                    transaction, variable.variable_value
                )
                break
        if variable_base is not None:
            base_total = variable_base
        elif positive_total > ZERO and negative_total == ZERO:
            base_total = max(
                ZERO, _money(amount - positive_total)
            )
        elif negative_total > ZERO and positive_total == ZERO:
            base_total = -max(
                ZERO, _money(amount - negative_total)
            )
        else:
            base_total = _money(amount - positive_total)
        allocated = ZERO
        for index, ((tax_type, account_id), tax) in enumerate(
            positive
        ):
            if index == len(positive) - 1:
                base = base_total - allocated
            else:
                base = _money(
                    base_total * tax / positive_total
                )
                allocated += base
            db.session.add(
                TaxTransactionDetail(
                    transaction_id=transaction.id,
                    tax_type=tax_type,
                    account_id=account_id,
                    transaction_date=transaction.transaction_date,
                    base_amount=_money(base),
                    tax_amount=_money(tax),
                )
            )
        allocated_negative = ZERO
        for index, ((tax_type, account_id), tax) in enumerate(
            negative
        ):
            if index == len(negative) - 1:
                base = base_total - allocated_negative
            else:
                base = _money(
                    base_total * (-tax) / negative_total
                )
                allocated_negative += base
            if variable_base is not None and positive_total == ZERO:
                base = -abs(base)
            db.session.add(
                TaxTransactionDetail(
                    transaction_id=transaction.id,
                    tax_type=tax_type,
                    account_id=account_id,
                    transaction_date=transaction.transaction_date,
                    base_amount=_money(base),
                    tax_amount=_money(tax),
                )
            )
        self._flush()

    def delete_for_transaction(self, transaction_id: str) -> None:
        self._repo.delete_for_transaction(transaction_id)

    def report(self, from_date: date, to_date: date) -> dict:
        rows = self._repo.list_range(from_date, to_date)
        output = {"base": ZERO, "tax": ZERO}
        input_ = {"base": ZERO, "tax": ZERO}
        items = []
        for row in rows:
            bucket = output if row.tax_type == "PPN_OUTPUT" else input_
            bucket["base"] += row.base_amount or ZERO
            bucket["tax"] += row.tax_amount or ZERO
            items.append(
                {
                    "transactionId": row.transaction_id,
                    "transactionNumber": getattr(
                        row.transaction,
                        "transaction_number",
                        None,
                    ),
                    "transactionDate": row.transaction_date.isoformat(),
                    "taxType": row.tax_type,
                    "accountCode": getattr(
                        row.account, "account_code", None
                    ),
                    "accountName": getattr(
                        row.account, "name", None
                    ),
                    "baseAmount": str(_money(row.base_amount or ZERO)),
                    "taxAmount": str(_money(row.tax_amount or ZERO)),
                }
            )
        return {
            "fromDate": from_date.isoformat(),
            "toDate": to_date.isoformat(),
            "output": {
                "baseAmount": str(_money(output["base"])),
                "taxAmount": str(_money(output["tax"])),
            },
            "input": {
                "baseAmount": str(_money(input_["base"])),
                "taxAmount": str(_money(input_["tax"])),
            },
            "netTaxAmount": str(
                _money(output["tax"] - input_["tax"])
            ),
            "items": items,
        }


__all__ = ["TaxDetailService"]
