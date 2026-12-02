import math
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_active_user, require_staff_or_above
from app.models import StockMovement, User
from app.schemas import MovementCreate, MovementOut, MovementType, Page
from app.services.movement_service import apply_movement, lock_active_product
from app.services.notification_service import notify_low_stock

router = APIRouter(prefix="/movements", tags=["movements"], dependencies=[Depends(get_current_active_user)])


@router.get("", response_model=Page[MovementOut])
def list_movements(
    product_id: Optional[int] = None,
    movement_type: Optional[MovementType] = None,
    performed_by: Optional[int] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    stmt = select(StockMovement)
    if product_id is not None:
        stmt = stmt.where(StockMovement.product_id == product_id)
    if movement_type:
        stmt = stmt.where(StockMovement.movement_type == movement_type)
    if performed_by is not None:
        stmt = stmt.where(StockMovement.performed_by == performed_by)
    if date_from:
        stmt = stmt.where(StockMovement.created_at >= date_from)
    if date_to:
        stmt = stmt.where(StockMovement.created_at <= date_to)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(
        stmt.order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return Page(items=items, total=total, page=page, page_size=page_size, pages=math.ceil(total / page_size))


@router.get("/{movement_id}", response_model=MovementOut)
def get_movement(movement_id: int, db: Session = Depends(get_db)):
    m = db.get(StockMovement, movement_id)
    if not m:
        raise HTTPException(status_code=404, detail="Movement not found")
    return m


@router.post("", response_model=MovementOut, status_code=201)
def create_movement(
    data: MovementCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_above),
):
    try:
        # SELECT ... FOR UPDATE — პარალელური მოძრაობები ერთმანეთს არ გადაფარავს
        product = lock_active_product(db, data.product_id)
        movement = apply_movement(
            db,
            product=product,
            movement_type=data.movement_type,
            quantity=data.quantity,
            reason=data.reason,
            user_id=current_user.id,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(movement)
    db.refresh(product)

    if product.current_stock <= product.min_stock_level:
        background_tasks.add_task(
            notify_low_stock,
            product_id=product.id,
            product_name=product.name,
            sku=product.sku,
            current_stock=product.current_stock,
            min_stock_level=product.min_stock_level,
        )
    return movement
