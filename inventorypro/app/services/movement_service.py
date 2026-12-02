from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Product, StockMovement


def apply_movement(
    db: Session,
    *,
    product: Product,
    movement_type: str,
    quantity: int,
    reason: str | None,
    user_id: int,
) -> StockMovement:
    """
    Adds a movement and updates product.current_stock. Does NOT commit —
    the caller owns the transaction. `product` must already be row-locked.
    """
    previous = product.current_stock
    if movement_type == "in":
        new = previous + quantity
    elif movement_type == "out":
        new = previous - quantity
    elif movement_type == "adjustment":
        new = quantity
    else:
        raise HTTPException(status_code=422, detail="Invalid movement_type")

    if new < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient stock: available {previous}, requested {quantity}",
        )

    movement = StockMovement(
        product_id=product.id,
        movement_type=movement_type,
        quantity=quantity,
        previous_stock=previous,
        new_stock=new,
        reason=reason,
        performed_by=user_id,
    )
    product.current_stock = new
    db.add(movement)
    return movement


def lock_active_product(db: Session, product_id: int) -> Product:
    product = db.execute(
        select(Product).where(Product.id == product_id).with_for_update()
    ).scalar_one_or_none()
    if product is None or not product.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active product not found")
    return product
