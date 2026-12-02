from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_active_user, require_admin, require_manager_or_above
from app.models import Category
from app.schemas import CategoryCreate, CategoryOut, CategoryUpdate

router = APIRouter(prefix="/categories", tags=["categories"], dependencies=[Depends(get_current_active_user)])


def _get_or_404(db: Session, category_id: int) -> Category:
    cat = db.get(Category, category_id)
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    return cat


@router.get("", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    return db.scalars(select(Category).where(Category.is_active.is_(True)).order_by(Category.name)).all()


@router.post("", response_model=CategoryOut, status_code=201, dependencies=[Depends(require_manager_or_above)])
def create_category(data: CategoryCreate, db: Session = Depends(get_db)):
    cat = Category(**data.model_dump())
    db.add(cat)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Category name already exists")
    db.refresh(cat)
    return cat


@router.put("/{category_id}", response_model=CategoryOut, dependencies=[Depends(require_manager_or_above)])
def update_category(category_id: int, data: CategoryUpdate, db: Session = Depends(get_db)):
    cat = _get_or_404(db, category_id)
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(cat, k, v)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Category name already exists")
    db.refresh(cat)
    return cat


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)])
def delete_category(category_id: int, db: Session = Depends(get_db)):
    cat = _get_or_404(db, category_id)
    cat.is_active = False
    db.commit()
