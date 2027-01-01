import pytest
from app.models.models import Transaction, ImportBatch, CSVImportIdentity
from app.services.csv_import_service import preview, commit

HEADER = "date,merchant,amount,type,reference\n"


def test_preview_no_writes_and_identical_legitimate_entries(db_session):
    data = HEADER + (
        "2026-03-01,Demo Store,10.25,expense,\n"
        "2026-03-01,Demo Store,10.25,expense,\n"
        "2026-03-02,Demo Store,10.25,income,REF-DEMO-1\n"
        "2026-03-02,Demo Store,10.25,income,REF-DEMO-1\n"
        "2026-03-02,Demo Store,12.25,income,REF-DEMO-1\n"
        "2026-02-30,Demo Store,10.25,income,\n"
        "2026-03-03,Demo Store,NaN,expense,\n"
        "2026-03-03,Demo Store,1,unknown,\n"
    )
    before = tuple(db_session.query(t).count() for t in (Transaction, ImportBatch, CSVImportIdentity))
    view = preview(db_session, data, "demo.csv", "explicit_type", "iso")
    assert (view["ready_count"], view["duplicate_count"], view["rejected_count"]) == (3, 1, 4)
    assert tuple(db_session.query(t).count() for t in (Transaction, ImportBatch, CSVImportIdentity)) == before
    result = commit(db_session, data, "demo.csv", "explicit_type", "iso", view["review_token"])
    assert (result["imported_count"], result["duplicate_count"], result["rejected_count"]) == (3, 1, 4)
    again = commit(db_session, data, "other-name.csv", "explicit_type", "iso", view["review_token"])
    assert (again["imported_count"], again["duplicate_count"], again["rejected_count"]) == (0, 4, 4)
    assert db_session.query(Transaction).count() == before[0] + 3
    assert db_session.query(ImportBatch).count() == before[1] + 1
    with pytest.raises(ValueError, match="changed"):
        commit(db_session, data.replace("10.25", "10.50"), "demo.csv", "explicit_type", "iso", view["review_token"])


@pytest.mark.parametrize("mode,expected", [
    ("positive_income", ["income","expense"]), ("positive_expense", ["expense","income"])
])
def test_signed_amount_and_explicit_date_format(db_session, mode, expected):
    data = "date,merchant,amount\n01/02/2026,Demo,12.30\n03/02/2026,Demo,-5.14\n"
    view = preview(db_session, data, "signed.csv", mode, "day_first")
    assert [x["transaction"]["transaction_type"] for x in view["rows"]] == expected
    assert view["rows"][0]["transaction"]["transaction_date"] == "2026-02-01"
    assert preview(db_session, data, "signed.csv", mode, "month_first")["rows"][0]["transaction"]["transaction_date"] == "2026-01-02"
    assert preview(db_session, data, "signed.csv", mode, "iso")["rejected_count"] == 2


def test_debit_credit_invalid_and_missing_data(db_session):
    data = "date,merchant,debit,credit\n2026-03-01,Demo,10.50,\n2026-03-02,Demo,0,15\n2026-03-03,Demo,5,5\n2026-03-04,Demo,0,0\n,Demo,3,\n2026-03-05,,3,\n2026-03-06,Demo,Inf,\n2026-03-07,Demo,0.001,\n"
    view = preview(db_session, data, "dc.csv", "debit_credit", "iso")
    assert view["ready_count"] == 2 and view["rejected_count"] == 6
    assert [row["transaction"]["transaction_type"] for row in view["rows"] if row["status"] == "ready"] == ["expense","income"]
    for row in view["rows"]:
        if row["status"] == "rejected":
            assert row["reason"] and row["transaction"] is None


@pytest.mark.parametrize("data", ["", HEADER, "date,merchant,type\n2026-03-01,Demo,expense\n",
                                    "date,Date,merchant,amount,type\n2026-03-01,2026-03-01,Demo,1,expense\n",
                                    HEADER + ("2026-03-01,Demo,1,expense,\n"*1001)])
def test_bad_file_limits(db_session, data):
    with pytest.raises(ValueError):
        preview(db_session,data,"bad.csv","explicit_type","iso")


def test_api_requires_confirmation_and_rejects_oversize(client, db_session):
    data = HEADER + "2026-04-01,Demo API,9.15,expense,DEMO-API-REF\n"
    files = {"file": ("demo.csv", data.encode(), "text/csv")}
    fields = {"mode": "explicit_type", "date_format": "iso"}
    before = db_session.query(Transaction).count()
    proposed = client.post("/api/transactions/import/preview", files=files, data=fields)
    assert proposed.status_code == 200, proposed.text
    assert proposed.json()["ready_count"] == 1
    assert db_session.query(Transaction).count() == before
    assert client.post("/api/transactions/import", files=files, data=fields).status_code == 422
    reviewed = dict(fields, confirmed="false", review_token=proposed.json()["review_token"])
    assert client.post("/api/transactions/import", files=files, data=reviewed).status_code == 400
    assert db_session.query(Transaction).count() == before
    reviewed["confirmed"] = "true"
    saved = client.post("/api/transactions/import", files=files, data=reviewed)
    assert saved.status_code == 200, saved.text
    assert saved.json()["imported_count"] == 1
    repeated = client.post("/api/transactions/import", files=files, data=reviewed)
    assert repeated.json()["duplicate_count"] == 1
    oversized = {"file": ("too-large.csv", b"x" * (1024*1024+1), "text/csv")}
    assert client.post("/api/transactions/import/preview", files=oversized, data=fields).status_code == 413
