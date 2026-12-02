from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_admin
from app.models import Product, StockMovement, User
from app.schemas import RoleUpdate, StatusUpdate, UserOut

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    return db.scalars(select(User).order_by(User.id)).all()


def _get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/users/{user_id}/role", response_model=UserOut)
def change_role(user_id: int, data: RoleUpdate, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    user = _get_user(db, user_id)
    if user.id == admin.id and data.role != "admin":
        raise HTTPException(status_code=400, detail="You cannot demote yourself")
    user.role = data.role
    db.commit()
    db.refresh(user)
    return user


@router.patch("/users/{user_id}/status", response_model=UserOut)
def change_status(user_id: int, data: StatusUpdate, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    user = _get_user(db, user_id)
    if user.id == admin.id and not data.is_active:
        raise HTTPException(status_code=400, detail="You cannot deactivate yourself")
    user.is_active = data.is_active
    db.commit()
    db.refresh(user)
    return user


@router.get("/stats")
def stats(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    now = datetime.now(timezone.utc)
    total_products = db.scalar(select(func.count(Product.id)).where(Product.is_active.is_(True)))
    low_stock = db.scalar(
        select(func.count(Product.id)).where(
            Product.is_active.is_(True), Product.current_stock <= Product.min_stock_level
        )
    )

    def movements_since(delta: timedelta) -> int:
        return db.scalar(select(func.count(StockMovement.id)).where(StockMovement.created_at >= now - delta))

    top = db.execute(
        select(Product.id, Product.name, Product.sku, func.count(StockMovement.id).label("movements"))
        .join(StockMovement, StockMovement.product_id == Product.id)
        .group_by(Product.id)
        .order_by(func.count(StockMovement.id).desc())
        .limit(5)
    ).all()

    return {
        "total_products": total_products,
        "low_stock_products": low_stock,
        "movements_last_24h": movements_since(timedelta(days=1)),
        "movements_last_7d": movements_since(timedelta(days=7)),
        "most_active_products": [
            {"product_id": r.id, "name": r.name, "sku": r.sku, "movements": r.movements} for r in top
        ],
    }
