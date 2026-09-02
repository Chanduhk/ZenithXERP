from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_container, get_company_context
from app.api.schemas.product import ProductCreate, ProductUpdate, ProductResponse
from app.api.schemas.pagination import PaginatedResponse
from app.core.di_container import DIContainer
from app.core.exceptions import ValidationError, IntegrityError
from app.services.product_service import ProductService

router = APIRouter(tags=["Products"])

@router.get("/", response_model=PaginatedResponse[ProductResponse])
def get_products(
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
    page: int = 1,
    per_page: int = 25,
    search: str = ""
):
    service = container.resolve(ProductService)
    result = service.get_products(company_id, page, per_page, search)
    return result

@router.get("/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    from app.repositories.product_repository import ProductRepository
    repo = container.resolve(ProductRepository)
    product = repo.get_by_id(product_id)
    if not product or product.company_id != company_id:
        raise HTTPException(status_code=404, detail="Product not found")
    return product

@router.post("/", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(
    data: ProductCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(ProductService)
    try:
        return service.create_product(company_id, data.model_dump(exclude_unset=True))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except IntegrityError as e:
        raise HTTPException(status_code=409, detail=str(e))

@router.put("/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: str,
    data: ProductUpdate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(ProductService)
    from app.repositories.product_repository import ProductRepository
    repo = container.resolve(ProductRepository)
    product = repo.get_by_id(product_id)
    if not product or product.company_id != company_id:
        raise HTTPException(status_code=404, detail="Product not found")

    try:
        return service.update_product(product_id, data.model_dump(exclude_unset=True))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except IntegrityError as e:
        raise HTTPException(status_code=409, detail=str(e))

@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(ProductService)
    from app.repositories.product_repository import ProductRepository
    repo = container.resolve(ProductRepository)
    product = repo.get_by_id(product_id)
    if not product or product.company_id != company_id:
        raise HTTPException(status_code=404, detail="Product not found")

    service.delete_product(product_id)
