import csv
import io
from datetime import datetime
from typing import List, Optional, Tuple, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, or_, desc, asc

from app.models.models import Transaction, ImportBatch
from app.schemas.schemas import TransactionCreate, TransactionUpdate, CSVImportResponse
from app.services.categorization_service import CategorizationService
from app.utils.helpers import parse_date, clean_text, CATEGORIES

class TransactionService:
    @staticmethod
    def get_transactions(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        search: Optional[str] = None,
        category: Optional[str] = None,
        transaction_type: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        min_amount: Optional[float] = None,
        max_amount: Optional[float] = None,
        sort_by: str = "date_desc",  # date_desc, date_asc, amount_desc, amount_asc
    ) -> Tuple[List[Transaction], int]:
        query = db.query(Transaction)

        if search:
            search_term = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    Transaction.merchant.ilike(search_term),
                    Transaction.description.ilike(search_term),
                    Transaction.reference.ilike(search_term)
                )
            )

        if category and category != "All":
            query = query.filter(Transaction.category == category)

        if transaction_type and transaction_type != "All":
            query = query.filter(Transaction.transaction_type == transaction_type.lower())

        if start_date:
            query = query.filter(Transaction.transaction_date >= start_date)

        if end_date:
            query = query.filter(Transaction.transaction_date <= end_date)

        if min_amount is not None:
            query = query.filter(Transaction.amount >= min_amount)

        if max_amount is not None:
            query = query.filter(Transaction.amount <= max_amount)

        total_count = query.count()

        if sort_by == "date_desc":
            query = query.order_by(desc(Transaction.transaction_date), desc(Transaction.id))
        elif sort_by == "date_asc":
            query = query.order_by(asc(Transaction.transaction_date), asc(Transaction.id))
        elif sort_by == "amount_desc":
            query = query.order_by(desc(Transaction.amount))
        elif sort_by == "amount_asc":
            query = query.order_by(asc(Transaction.amount))
        else:
            query = query.order_by(desc(Transaction.transaction_date))

        items = query.offset(skip).limit(limit).all()
        return items, total_count

    @staticmethod
    def get_by_id(db: Session, transaction_id: int) -> Optional[Transaction]:
        return db.query(Transaction).filter(Transaction.id == transaction_id).first()

    @staticmethod
    def create(db: Session, data: TransactionCreate) -> Transaction:
        # If category is not provided or "Other", auto-categorize
        category = data.category
        if not category or category == "Other":
            cat_res = CategorizationService.categorize(data.description, data.merchant, data.amount)
            category = cat_res.category

        txn = Transaction(
            merchant=clean_text(data.merchant),
            description=clean_text(data.description),
            amount=round(float(data.amount), 2),
            transaction_type=data.transaction_type.lower(),
            category=category,
            payment_method=data.payment_method,
            transaction_date=parse_date(data.transaction_date),
            reference=data.reference,
            is_recurring=data.is_recurring,
        )
        db.add(txn)
        db.commit()
        db.refresh(txn)
        return txn

    @staticmethod
    def update(db: Session, transaction_id: int, data: TransactionUpdate) -> Optional[Transaction]:
        txn = db.query(Transaction).filter(Transaction.id == transaction_id).first()
        if not txn:
            return None

        update_dict = data.dict(exclude_unset=True)
        if "merchant" in update_dict and update_dict["merchant"]:
            txn.merchant = clean_text(update_dict["merchant"])
        if "description" in update_dict and update_dict["description"]:
            txn.description = clean_text(update_dict["description"])
        if "amount" in update_dict and update_dict["amount"] is not None:
            txn.amount = round(float(update_dict["amount"]), 2)
        if "transaction_type" in update_dict and update_dict["transaction_type"]:
            txn.transaction_type = update_dict["transaction_type"].lower()
        if "category" in update_dict and update_dict["category"]:
            txn.category = update_dict["category"]
        if "payment_method" in update_dict and update_dict["payment_method"]:
            txn.payment_method = update_dict["payment_method"]
        if "transaction_date" in update_dict and update_dict["transaction_date"]:
            txn.transaction_date = parse_date(update_dict["transaction_date"])
        if "reference" in update_dict:
            txn.reference = update_dict["reference"]
        if "is_recurring" in update_dict and update_dict["is_recurring"] is not None:
            txn.is_recurring = update_dict["is_recurring"]

        db.commit()
        db.refresh(txn)
        return txn

    @staticmethod
    def delete(db: Session, transaction_id: int) -> bool:
        txn = db.query(Transaction).filter(Transaction.id == transaction_id).first()
        if not txn:
            return False
        db.delete(txn)
        db.commit()
        return True

    @staticmethod
    def export_csv(db: Session, **filter_kwargs) -> str:
        """Export transactions to CSV format string"""
        txns, _ = TransactionService.get_transactions(db, skip=0, limit=10000, **filter_kwargs)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "ID", "Date", "Merchant", "Description", "Amount", "Type", "Category", "Payment Method", "Reference", "Is Recurring"
        ])
        for t in txns:
            writer.writerow([
                t.id,
                t.transaction_date,
                t.merchant,
                t.description,
                t.amount,
                t.transaction_type,
                t.category,
                t.payment_method,
                t.reference or "",
                "Yes" if t.is_recurring else "No"
            ])
        return output.getvalue()

    @staticmethod
    def preview_csv(db: Session, file_content: str, filename: str, mode: str, date_format: str):
        from app.services.csv_import_service import preview
        return preview(db, file_content, filename, mode, date_format)

    @staticmethod
    def import_csv(db: Session, file_content: str, filename: str, mode: str, date_format: str, review_token: str):
        from app.services.csv_import_service import commit
        return commit(db, file_content, filename, mode, date_format, review_token)
