from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_container, get_company_context
from app.api.schemas.vendor import VendorCreate, VendorUpdate, VendorResponse
from app.api.schemas.pagination import PaginatedResponse
from app.core.di_container import DIContainer
from app.core.exceptions import ValidationError, IntegrityError
from app.services.vendor_service import VendorService

router = APIRouter(tags=["Vendors"])

@router.get("/", response_model=PaginatedResponse[VendorResponse])
def get_vendors(
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
    page: int = 1,
    per_page: int = 25,
    search: str = ""
):
    service = container.resolve(VendorService)
    result = service.get_vendors(company_id, page, per_page, search)
    return result

@router.get("/{vendor_id}", response_model=VendorResponse)
def get_vendor(
    vendor_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    from app.repositories.vendor_repository import VendorRepository
    repo = container.resolve(VendorRepository)
    vendor = repo.get_by_id(vendor_id)
    if not vendor or vendor.company_id != company_id:
        raise HTTPException(status_code=404, detail="Vendor not found")
    return vendor

@router.post("/", response_model=VendorResponse, status_code=status.HTTP_201_CREATED)
def create_vendor(
    data: VendorCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(VendorService)
    try:
        return service.create_vendor(company_id, data.model_dump(exclude_unset=True))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except IntegrityError as e:
        raise HTTPException(status_code=409, detail=str(e))

@router.put("/{vendor_id}", response_model=VendorResponse)
def update_vendor(
    vendor_id: str,
    data: VendorUpdate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(VendorService)
    from app.repositories.vendor_repository import VendorRepository
    repo = container.resolve(VendorRepository)
    vendor = repo.get_by_id(vendor_id)
    if not vendor or vendor.company_id != company_id:
        raise HTTPException(status_code=404, detail="Vendor not found")

    try:
        return service.update_vendor(vendor_id, data.model_dump(exclude_unset=True))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except IntegrityError as e:
        raise HTTPException(status_code=409, detail=str(e))

@router.delete("/{vendor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_vendor(
    vendor_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(VendorService)
    from app.repositories.vendor_repository import VendorRepository
    repo = container.resolve(VendorRepository)
    vendor = repo.get_by_id(vendor_id)
    if not vendor or vendor.company_id != company_id:
        raise HTTPException(status_code=404, detail="Vendor not found")

    service.delete_vendor(vendor_id)
