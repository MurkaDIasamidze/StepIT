from datetime import datetime
from decimal import Decimal
from typing import Generic, Literal, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, EmailStr, Field

T = TypeVar("T")
Role = Literal["staff", "manager", "admin"]
MovementType = Literal["in", "out", "adjustment"]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


# ---- auth / users ----
class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=150)
    password: str = Field(min_length=8, max_length=72)


class UserOut(ORMModel):
    id: int
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RoleUpdate(BaseModel):
    role: Role


class StatusUpdate(BaseModel):
    is_active: bool


# ---- categories ----
class CategoryBase(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = None


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class CategoryOut(ORMModel, CategoryBase):
    id: int
    is_active: bool


# ---- products ----
class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    sku: str = Field(min_length=1, max_length=50)
    description: Optional[str] = None
    category_id: int
    unit: str = Field(default="ცალი", max_length=20)
    current_stock: int = Field(default=0, ge=0)
    min_stock_level: int = Field(default=5, ge=0)
    price: Optional[Decimal] = Field(default=None, ge=0, max_digits=10, decimal_places=2)


class ProductUpdate(BaseModel):
    # current_stock განზრახ არ არის — იცვლება მხოლოდ StockMovement-ით
    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    sku: Optional[str] = Field(default=None, min_length=1, max_length=50)
    description: Optional[str] = None
    category_id: Optional[int] = None
    unit: Optional[str] = Field(default=None, max_length=20)
    min_stock_level: Optional[int] = Field(default=None, ge=0)
    price: Optional[Decimal] = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    is_active: Optional[bool] = None


class ProductOut(ORMModel):
    id: int
    name: str
    sku: str
    description: Optional[str]
    category_id: int
    unit: str
    current_stock: int
    min_stock_level: int
    price: Optional[Decimal]
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]


# ---- movements ----
class MovementCreate(BaseModel):
    product_id: int
    movement_type: MovementType
    quantity: int = Field(gt=0)
    reason: Optional[str] = Field(default=None, max_length=255)


class MovementOut(ORMModel):
    id: int
    product_id: int
    movement_type: str
    quantity: int
    previous_stock: int
    new_stock: int
    reason: Optional[str]
    performed_by: int
    created_at: datetime
