from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form, Response
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.models.models import Transaction
from app.schemas.schemas import (
    TransactionCreate, TransactionUpdate, TransactionResponse, CSVImportResponse
)
from app.services.transaction_service import TransactionService
from app.services.csv_import_service import MAX_BYTES
import csv

router = APIRouter(prefix="/transactions", tags=["Transactions"])

@router.get("", response_model=List[TransactionResponse])
def list_transactions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    search: Optional[str] = None,
    category: Optional[str] = None,
    transaction_type: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
    sort_by: str = Query("date_desc", pattern="^(date_desc|date_asc|amount_desc|amount_asc)$"),
    db: Session = Depends(get_db)
):
    items, total = TransactionService.get_transactions(
        db=db,
        skip=skip,
        limit=limit,
        search=search,
        category=category,
        transaction_type=transaction_type,
        start_date=start_date,
        end_date=end_date,
        min_amount=min_amount,
        max_amount=max_amount,
        sort_by=sort_by
    )
    return items

@router.post("", response_model=TransactionResponse, status_code=201)
def create_transaction(data: TransactionCreate, db: Session = Depends(get_db)):
    return TransactionService.create(db, data)

async def csv_content(file: UploadFile):
    if not file.filename or not file.filename.lower().endswith(".csv") or len(file.filename) > 255:
        raise HTTPException(status_code=400, detail="Choose a CSV file.")
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="CSV exceeds the 1 MiB limit.")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="CSV must be UTF-8 encoded.") from None


@router.post("/import/preview")
async def preview_transactions_csv(file: UploadFile = File(...), mode: str = Form(...),
                                   date_format: str = Form(...), db: Session = Depends(get_db)):
    text = await csv_content(file)
    try:
        return TransactionService.preview_csv(db, text, file.filename, mode, date_format)
    except (ValueError, csv.Error) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None


@router.post("/import", response_model=CSVImportResponse)
async def import_transactions_csv(file: UploadFile = File(...), mode: str = Form(...),
                                  date_format: str = Form(...), review_token: str = Form(...),
                                  confirmed: bool = Form(...), db: Session = Depends(get_db)):
    if not confirmed:
        raise HTTPException(status_code=400, detail="Review the preview and confirm before importing.")
    text = await csv_content(file)
    try:
        return TransactionService.import_csv(db, text, file.filename, mode, date_format, review_token)
    except (ValueError, csv.Error) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None


@router.get("/export", response_class=PlainTextResponse)
def export_transactions_csv(
    category: Optional[str] = None,
    transaction_type: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    csv_text = TransactionService.export_csv(
        db=db,
        category=category,
        transaction_type=transaction_type,
        start_date=start_date,
        end_date=end_date
    )
    return PlainTextResponse(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=transactions_export.csv"}
    )

@router.get("/{txn_id}", response_model=TransactionResponse)
def get_transaction(txn_id: int, db: Session = Depends(get_db)):
    txn = TransactionService.get_by_id(db, txn_id)
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return txn

@router.put("/{txn_id}", response_model=TransactionResponse)
def update_transaction(txn_id: int, data: TransactionUpdate, db: Session = Depends(get_db)):
    txn = TransactionService.update(db, txn_id, data)
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return txn

@router.delete("/{txn_id}", status_code=204)
def delete_transaction(txn_id: int, db: Session = Depends(get_db)):
    deleted = TransactionService.delete(db, txn_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return Response(status_code=204)
