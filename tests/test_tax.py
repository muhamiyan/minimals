"""Tax detail — auto-populate PPN output/input + report."""
from __future__ import annotations

from datetime import date


def _account(admin, code, name, type_, normal):
    response = admin.post(
        "/api/v1/coa/accounts",
        json={
            "accountCode": code,
            "name": name,
            "accountType": type_,
            "normalBalance": normal,
        },
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def _setup_tax(admin):
    cash = _account(admin, "1.1.01", "Kas", "ASSET", "DEBIT")
    revenue = _account(admin, "4.1.01", "Pendapatan", "REVENUE", "CREDIT")
    expense = _account(admin, "6.1.01", "Beban", "EXPENSE", "DEBIT")
    output = _account(
        admin, "2.1.03", "PPN Keluaran", "LIABILITY", "CREDIT"
    )
    input_ = _account(
        admin, "1.1.25", "PPN Masukan", "ASSET", "DEBIT"
    )
    response = admin.patch(
        "/api/v1/company",
        json={
            "outputTaxAccountId": output["id"],
            "inputTaxAccountId": input_["id"],
        },
    )
    assert response.status_code == 200, response.get_json()
    return cash, revenue, expense, output, input_


def _manual(admin, lines, description="Pajak"):
    response = admin.post(
        "/api/v1/journals/manual",
        json={
            "transactionDate": date.today().isoformat(),
            "description": description,
            "lines": lines,
        },
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def _report(admin):
    response = admin.get(
        "/api/v1/reports/tax",
        query_string={
            "from_date": date.today().isoformat(),
            "to_date": date.today().isoformat(),
        },
    )
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def test_tax_output_autopopulated(admin):
    cash, revenue, _expense, output, _input = _setup_tax(admin)
    journal = _manual(
        admin,
        [
            {
                "accountId": cash["id"],
                "position": "DEBIT",
                "amount": "111",
            },
            {
                "accountId": revenue["id"],
                "position": "CREDIT",
                "amount": "100",
            },
            {
                "accountId": output["id"],
                "position": "CREDIT",
                "amount": "11",
            },
        ],
    )
    posted = admin.post(
        f"/api/v1/journals/manual/{journal['id']}/post"
    )
    assert posted.status_code == 200, posted.get_json()

    report = _report(admin)
    assert report["output"]["baseAmount"] == "100.00"
    assert report["output"]["taxAmount"] == "11.00"
    assert report["netTaxAmount"] == "11.00"
    assert len(report["items"]) == 1
    assert report["items"][0]["taxType"] == "PPN_OUTPUT"


def test_tax_input_autopopulated(admin):
    cash, _revenue, expense, _output, input_ = _setup_tax(admin)
    journal = _manual(
        admin,
        [
            {
                "accountId": expense["id"],
                "position": "DEBIT",
                "amount": "100",
            },
            {
                "accountId": input_["id"],
                "position": "DEBIT",
                "amount": "11",
            },
            {
                "accountId": cash["id"],
                "position": "CREDIT",
                "amount": "111",
            },
        ],
    )
    admin.post(f"/api/v1/journals/manual/{journal['id']}/post")

    report = _report(admin)
    assert report["input"]["baseAmount"] == "100.00"
    assert report["input"]["taxAmount"] == "11.00"
    assert report["netTaxAmount"] == "-11.00"


def test_void_removes_tax_detail(admin):
    cash, revenue, _expense, output, _input = _setup_tax(admin)
    journal = _manual(
        admin,
        [
            {
                "accountId": cash["id"],
                "position": "DEBIT",
                "amount": "111",
            },
            {
                "accountId": revenue["id"],
                "position": "CREDIT",
                "amount": "100",
            },
            {
                "accountId": output["id"],
                "position": "CREDIT",
                "amount": "11",
            },
        ],
    )
    admin.post(f"/api/v1/journals/manual/{journal['id']}/post")
    assert len(_report(admin)["items"]) == 1

    voided = admin.post(
        f"/api/v1/transactions/{journal['id']}/void",
        json={"reason": "INPUT_ERROR"},
    )
    assert voided.status_code == 200, voided.get_json()
    assert _report(admin)["items"] == []


def test_foreign_currency_tax_base_uses_base_currency(admin):
    cash, revenue, _expense, output, _input = _setup_tax(admin)
    response = admin.post(
        "/api/v1/journals/manual",
        json={
            "transactionDate": date.today().isoformat(),
            "description": "PPN valas",
            "currencyCode": "USD",
            "exchangeRate": "16000",
            "lines": [
                {
                    "accountId": cash["id"],
                    "position": "DEBIT",
                    "amount": "111",
                },
                {
                    "accountId": revenue["id"],
                    "position": "CREDIT",
                    "amount": "100",
                },
                {
                    "accountId": output["id"],
                    "position": "CREDIT",
                    "amount": "11",
                },
            ],
        },
    )
    assert response.status_code == 201, response.get_json()
    journal = response.get_json()
    posted = admin.post(
        f"/api/v1/journals/manual/{journal['id']}/post"
    )
    assert posted.status_code == 200, posted.get_json()

    report = _report(admin)
    assert report["output"]["baseAmount"] == "1600000.00"
    assert report["output"]["taxAmount"] == "176000.00"


def test_foreign_currency_tax_variable_base_uses_base_currency(admin):
    cash, revenue, _expense, output, _input = _setup_tax(admin)
    template = admin.post(
        "/api/v1/templates",
        json={
            "name": "PPN Valas Variabel",
            "category": "INCOME",
            "lines": [
                {
                    "lineOrder": 1,
                    "position": "DEBIT",
                    "formula": "amount",
                    "accountId": cash["id"],
                },
                {
                    "lineOrder": 2,
                    "position": "CREDIT",
                    "formula": "taxBaseAmount",
                    "accountId": revenue["id"],
                },
                {
                    "lineOrder": 3,
                    "position": "CREDIT",
                    "formula": "taxBaseAmount * 0.11",
                    "accountId": output["id"],
                },
            ],
        },
    )
    assert template.status_code == 201, template.get_json()
    created = admin.post(
        "/api/v1/transactions",
        json={
            "templateId": template.get_json()["id"],
            "transactionDate": date.today().isoformat(),
            "amount": "111",
            "currencyCode": "USD",
            "exchangeRate": "16000",
            "description": "PPN valas variabel",
            "variables": {"taxBaseAmount": "100"},
        },
    )
    assert created.status_code == 201, created.get_json()
    posted = admin.post(
        f"/api/v1/transactions/{created.get_json()['id']}/post"
    )
    assert posted.status_code == 200, posted.get_json()

    report = _report(admin)
    assert report["output"]["baseAmount"] == "1600000.00"
    assert report["output"]["taxAmount"] == "176000.00"
