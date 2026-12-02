import math
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_active_user, require_admin, require_manager_or_above
from app.models import Category, Product, StockMovement
from app.schemas import MovementOut, Page, ProductCreate, ProductOut, ProductUpdate
from app.services.movement_service import apply_movement

router = APIRouter(prefix="/products", tags=["products"], dependencies=[Depends(get_current_active_user)])

SORT_COLUMNS = {"name": Product.name, "current_stock": Product.current_stock, "created_at": Product.created_at}


def _get_or_404(db: Session, product_id: int) -> Product:
    p = db.get(Product, product_id)
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    return p


def _check_category(db: Session, category_id: int):
    cat = db.get(Category, category_id)
    if not cat or not cat.is_active:
        raise HTTPException(status_code=400, detail="Category does not exist or is inactive")


@router.get("", response_model=Page[ProductOut])
def list_products(
    search: Optional[str] = None,
    category_id: Optional[int] = None,
    low_stock: Optional[bool] = None,
    is_active: Optional[bool] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: Literal["name", "current_stock", "created_at"] = "name",
    order: Literal["asc", "desc"] = "asc",
    db: Session = Depends(get_db),
):
    stmt = select(Product)
    if search:
        like = f"%{search}%"
        stmt = stmt.where(or_(Product.name.ilike(like), Product.sku.ilike(like)))
    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)
    if low_stock:
        stmt = stmt.where(Product.current_stock <= Product.min_stock_level)
    if is_active is not None:
        stmt = stmt.where(Product.is_active.is_(is_active))

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    col = SORT_COLUMNS[sort_by]
    stmt = stmt.order_by(col.desc() if order == "desc" else col.asc(), Product.id)
    items = db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    return Page(items=items, total=total, page=page, page_size=page_size, pages=math.ceil(total / page_size))


# სტატიკური გზები {id}-მდე უნდა იყოს გამოცხადებული
@router.get("/low-stock", response_model=list[ProductOut])
def low_stock_products(db: Session = Depends(get_db)):
    return db.scalars(
        select(Product)
        .where(Product.is_active.is_(True), Product.current_stock <= Product.min_stock_level)
        .order_by(Product.current_stock, Product.name)
    ).all()


@router.get("/sku/{sku}", response_model=ProductOut)
def get_by_sku(sku: str, db: Session = Depends(get_db)):
    p = db.scalar(select(Product).where(Product.sku == sku))
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    return p


@router.get("/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: Session = Depends(get_db)):
    return _get_or_404(db, product_id)


@router.get("/{product_id}/movements", response_model=Page[MovementOut])
def product_movements(
    product_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    _get_or_404(db, product_id)
    base = select(StockMovement).where(StockMovement.product_id == product_id)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    items = db.scalars(
        base.order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return Page(items=items, total=total, page=page, page_size=page_size, pages=math.ceil(total / page_size))


@router.post("", response_model=ProductOut, status_code=201)
def create_product(data: ProductCreate, db: Session = Depends(get_db), user=Depends(require_manager_or_above)):
    _check_category(db, data.category_id)
    if db.scalar(select(Product.id).where(Product.sku == data.sku)):
        raise HTTPException(status_code=400, detail="SKU already exists")

    payload = data.model_dump()
    initial_stock = payload.pop("current_stock")
    product = Product(**payload, current_stock=0)
    db.add(product)
    try:
        db.flush()
        if initial_stock > 0:
            apply_movement(
                db, product=product, movement_type="in", quantity=initial_stock,
                reason="Initial stock", user_id=user.id,
            )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="SKU already exists")
    db.refresh(product)
    return product


@router.put("/{product_id}", response_model=ProductOut, dependencies=[Depends(require_manager_or_above)])
def update_product(product_id: int, data: ProductUpdate, db: Session = Depends(get_db)):
    product = _get_or_404(db, product_id)
    changes = data.model_dump(exclude_unset=True)
    if "category_id" in changes:
        _check_category(db, changes["category_id"])
    for k, v in changes.items():
        setattr(product, k, v)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="SKU already exists")
    db.refresh(product)
    return product


@router.delete("/{product_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_product(product_id: int, db: Session = Depends(get_db)):
    product = _get_or_404(db, product_id)
    product.is_active = False
    db.commit()
