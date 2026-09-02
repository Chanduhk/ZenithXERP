from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_container, get_company_context
from app.api.schemas.customer import CustomerCreate, CustomerUpdate, CustomerResponse
from app.api.schemas.pagination import PaginatedResponse
from app.core.di_container import DIContainer
from app.core.exceptions import ValidationError, IntegrityError
from app.services.customer_service import CustomerService

router = APIRouter(tags=["Customers"])

@router.get("/", response_model=PaginatedResponse[CustomerResponse])
def get_customers(
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
    page: int = 1,
    per_page: int = 25,
    search: str = ""
):
    service = container.resolve(CustomerService)
    result = service.get_customers(company_id, page, per_page, search)
    return result

@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer(
    customer_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    from app.repositories.customer_repository import CustomerRepository
    repo = container.resolve(CustomerRepository)
    customer = repo.get_by_id(customer_id)
    if not customer or customer.company_id != company_id:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer

@router.post("/", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def create_customer(
    data: CustomerCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(CustomerService)
    try:
        return service.create_customer(company_id, data.model_dump(exclude_unset=True))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except IntegrityError as e:
        raise HTTPException(status_code=409, detail=str(e))

@router.put("/{customer_id}", response_model=CustomerResponse)
def update_customer(
    customer_id: str,
    data: CustomerUpdate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(CustomerService)
    # Validate exists and belongs to company
    from app.repositories.customer_repository import CustomerRepository
    repo = container.resolve(CustomerRepository)
    customer = repo.get_by_id(customer_id)
    if not customer or customer.company_id != company_id:
        raise HTTPException(status_code=404, detail="Customer not found")

    try:
        return service.update_customer(customer_id, data.model_dump(exclude_unset=True))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except IntegrityError as e:
        raise HTTPException(status_code=409, detail=str(e))

@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(
    customer_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(CustomerService)
    from app.repositories.customer_repository import CustomerRepository
    repo = container.resolve(CustomerRepository)
    customer = repo.get_by_id(customer_id)
    if not customer or customer.company_id != company_id:
        raise HTTPException(status_code=404, detail="Customer not found")

    service.delete_customer(customer_id)
