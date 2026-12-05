from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.entities import Product
from app.schemas.entities import ProductCreate, ProductRead

router = APIRouter(prefix="/api/products", tags=["Products"])


@router.get("", response_model=list[ProductRead], summary="List all catalog products")
def list_products(db: Session = Depends(get_db)) -> list[Product]:
    """Return products ordered alphabetically by name."""
    stmt = select(Product).order_by(Product.name.asc(), Product.id.asc())
    return list(db.scalars(stmt).all())


@router.post(
    "",
    response_model=ProductRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new catalog product",
)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
) -> Product:
    """Create a retail product with validated Decimal pricing."""
    product = Product(
        name=payload.name,
        category=payload.category,
        unit=payload.unit,
        regular_price=payload.regular_price,
        unit_cost=payload.unit_cost,
        active=payload.active,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product
