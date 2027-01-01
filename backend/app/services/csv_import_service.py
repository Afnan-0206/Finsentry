"""Review-first, bounded CSV ingestion without guessed financial semantics."""
import csv
import hashlib
import io
import json
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

from sqlalchemy.exc import IntegrityError

from app.models.models import CSVImportIdentity, ImportBatch, Transaction
from app.services.categorization_service import CategorizationService
from app.utils.helpers import CATEGORIES, clean_text

MAX_BYTES = 1024 * 1024
MAX_ROWS = 1000
MODES = {"explicit_type", "positive_income", "positive_expense", "debit_credit"}
FORMATS = {
    "iso": ("%Y-%m-%d", r"\d{4}-\d{2}-\d{2}"),
    "day_first": ("%d/%m/%Y", r"\d{2}/\d{2}/\d{4}"),
    "month_first": ("%m/%d/%Y", r"\d{2}/\d{2}/\d{4}"),
}
ALIASES = {
    "date": ("date", "transaction_date", "txn_date"),
    "merchant": ("merchant", "vendor", "payee", "party"),
    "description": ("description", "narration", "particulars", "memo"),
    "amount": ("amount", "txn_amount", "value"),
    "type": ("type", "transaction_type", "cr/dr", "txn_type"),
    "debit": ("debit", "withdrawal"),
    "credit": ("credit", "deposit"),
    "category": ("category", "category_name"),
    "method": ("payment_method", "mode", "method"),
    "reference": ("reference", "ref_no", "ref", "txn_id", "transaction_id"),
}


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def fingerprint(data):
    return digest(json.dumps([data[k] for k in ("transaction_date", "merchant",
                  "description", "amount", "transaction_type")], ensure_ascii=False))


def amount(raw, allow_zero=False):
    if not re.fullmatch(r"[+-]?\d+(?:\.\d{1,2})?", raw):
        raise ValueError("Amount must be a finite decimal with at most two decimal places.")
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError("Invalid amount") from None
    if abs(value) > Decimal("100000000000") or (not allow_zero and not value):
        raise ValueError("Amount is zero or outside the supported range.")
    return value


def prepare(db, text, filename, mode, date_format):
    if mode not in MODES or date_format not in FORMATS:
        raise ValueError("Select an amount convention and exact date format.")
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise ValueError("CSV exceeds the 1 MiB limit.")
    token = digest(json.dumps([text, mode, date_format], ensure_ascii=False))
    reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
    headers = reader.fieldnames or []
    normalized = [h.strip().lower().replace(" ", "_") for h in headers]
    if not headers or any(not h for h in normalized) or len(set(normalized)) != len(normalized):
        raise ValueError("CSV has an empty or duplicate header.")
    mapping = dict(zip(normalized, headers))
    columns = {}
    for name, aliases in ALIASES.items():
        matches = [mapping[k] for k in aliases if k in mapping]
        if len(matches) > 1:
            raise ValueError("Ambiguous repeated columns for " + name)
        if matches:
            columns[name] = matches[0]
    needed = {"date"} | ({"debit", "credit"} if mode == "debit_credit" else {"amount"})
    if mode == "explicit_type":
        needed.add("type")
    if not needed <= columns.keys() or not ({"merchant", "description"} & columns.keys()):
        raise ValueError("Missing required date, merchant/description, or selected amount columns.")
    rows = []
    seen = {}
    def value(row, name):
        return (row.get(columns.get(name, ""), "") or "").strip()
    for number, row in enumerate(reader, 1):
        if number > MAX_ROWS:
            raise ValueError("CSV exceeds 1,000 data rows.")
        item = {"row": number, "status": "rejected", "reason": "", "transaction": None}
        rows.append(item)
        try:
            if None in row or any(v is None for v in row.values()):
                raise ValueError("Wrong number of columns.")
            raw_date = value(row, "date")
            fmt, shape = FORMATS[date_format]
            if not re.fullmatch(shape, raw_date):
                raise ValueError("Date does not match the selected format.")
            try:
                date = datetime.strptime(raw_date, fmt).date().isoformat()
            except ValueError:
                raise ValueError("Invalid calendar date.") from None
            merchant = value(row, "merchant")
            desc = value(row, "description") or merchant
            merchant = merchant or desc[:100]
            if not merchant or not desc or len(merchant) > 100 or len(desc) > 255:
                raise ValueError("Missing or too long merchant/description.")
            if mode == "debit_credit":
                debit = amount(value(row, "debit") or "0", True)
                credit = amount(value(row, "credit") or "0", True)
                if debit < 0 or credit < 0 or (debit > 0) == (credit > 0):
                    raise ValueError("Exactly one debit/credit column must have a positive amount.")
                amt, kind = (debit, "expense") if debit else (credit, "income")
            else:
                amt = amount(value(row, "amount"))
                if mode == "explicit_type":
                    types = {"expense":"expense", "debit":"expense", "dr":"expense",
                             "income":"income", "credit":"income", "cr":"income"}
                    kind = types.get(value(row, "type").lower())
                    if not kind or amt <= 0:
                        raise ValueError("Explicit type requires a positive amount and recognized income/expense type.")
                else:
                    kind = "income" if (amt > 0) == (mode == "positive_income") else "expense"
                    amt = abs(amt)
            ref = value(row, "reference") or None
            method = value(row, "method") or "Unspecified"
            if (ref and len(ref) > 100) or len(method) > 50:
                raise ValueError("Reference or payment method is too long.")
            category = value(row, "category")
            if category not in CATEGORIES:
                category = CategorizationService.categorize(desc, merchant, float(amt)).category
            data = dict(merchant=clean_text(merchant), description=clean_text(desc),
                        amount=float(amt), transaction_type=kind, category=category,
                        payment_method=method, transaction_date=date, reference=ref)
            fp = fingerprint(data)
            # No-reference identity is the exact original file bytes/interpretation and
            # row position, allowing genuinely distinct identical entries in a file.
            identity = digest("reference:" + ref) if ref else digest(f"row:{token}:{number}")
            previous = seen.get(identity)
            stored = db.get(CSVImportIdentity, identity)
            if stored:
                previous = stored.fingerprint
            # Existing legacy import or manually-entered reference: never erase newer data.
            if ref and previous is None:
                matches = db.query(Transaction).filter(Transaction.reference == ref).all()
                if matches:
                    previous = fingerprint({k: getattr(matches[0], k) for k in data})
                    if len(matches) != 1:
                        previous = "conflicting"
            if previous is not None:
                if previous != fp:
                    raise ValueError("Reference conflicts with another transaction; review manually.")
                item.update(status="duplicate", reason="Already present or repeated reference.", transaction=data)
                continue
            seen[identity] = fp
            item.update(status="ready", transaction=data, identity=identity, fingerprint=fp)
        except ValueError as exc:
            item["reason"] = str(exc)
    if not rows:
        raise ValueError("CSV contains no data rows.")
    return token, rows


def counts(rows):
    return {status + "_count": sum(row["status"] == status for row in rows)
            for status in ("ready", "duplicate", "rejected")}


def preview(db, text, filename, mode, date_format):
    token, rows = prepare(db, text, filename, mode, date_format)
    return dict(filename=filename, review_token=token, rows=rows, **counts(rows))


def commit(db, text, filename, mode, date_format, review_token):
    token, rows = prepare(db, text, filename, mode, date_format)
    if token != review_token:
        raise ValueError("CSV or import options changed. Preview again before confirming.")
    batch = None
    imported = []
    try:
        if any(row["status"] == "ready" for row in rows):
            batch = ImportBatch(filename=filename, imported_count=0, rejected_count=0)
            db.add(batch)
            db.flush()
        for row in rows:
            if row["status"] != "ready":
                continue
            try:
                with db.begin_nested():
                    db.add(CSVImportIdentity(identity=row["identity"], fingerprint=row["fingerprint"]))
                    db.flush()
                    txn = Transaction(**row["transaction"], import_batch_id=batch.id)
                    db.add(txn)
                    db.flush()
                imported.append(txn)
            except IntegrityError:
                existing = db.get(CSVImportIdentity, row["identity"])
                if not existing:
                    raise
                if existing.fingerprint == row["fingerprint"]:
                    row.update(status="duplicate", reason="Imported concurrently.")
                else:
                    row.update(status="rejected", reason="Reference conflicts with another transaction.")
        tally = counts(rows)
        if batch:
            batch.imported_count = len(imported)
            batch.rejected_count = tally["rejected_count"]
        db.commit()
    except Exception:
        db.rollback()
        raise
    return dict(batch_id=batch.id if batch else 0, filename=filename, imported_count=len(imported),
                duplicate_count=tally["duplicate_count"], rejected_count=tally["rejected_count"],
                errors=[f"Row {r['row']}: {r['reason']}" for r in rows if r["status"] == "rejected"],
                sample_imported=imported[:10])
