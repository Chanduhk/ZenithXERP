from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_container, get_company_context
from app.api.schemas.service import ServiceCreate, ServiceUpdate, ServiceResponse
from app.api.schemas.pagination import PaginatedResponse
from app.core.di_container import DIContainer
from app.core.exceptions import ValidationError
from app.services.service_item_service import ServiceItemService

router = APIRouter(tags=["Services"])

@router.get("/", response_model=PaginatedResponse[ServiceResponse])
def get_services(
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
    page: int = 1,
    per_page: int = 25,
    search: str = ""
):
    service = container.resolve(ServiceItemService)
    result = service.get_services(company_id, page, per_page, search)
    return result

@router.get("/{service_id}", response_model=ServiceResponse)
def get_service(
    service_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    from app.repositories.service_repository import ServiceRepository
    repo = container.resolve(ServiceRepository)
    service_item = repo.get_by_id(service_id)
    if not service_item or service_item.company_id != company_id:
        raise HTTPException(status_code=404, detail="Service not found")
    return service_item

@router.post("/", response_model=ServiceResponse, status_code=status.HTTP_201_CREATED)
def create_service(
    data: ServiceCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(ServiceItemService)
    try:
        return service.create_service(company_id, data.model_dump(exclude_unset=True))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))

@router.put("/{service_id}", response_model=ServiceResponse)
def update_service(
    service_id: str,
    data: ServiceUpdate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(ServiceItemService)
    from app.repositories.service_repository import ServiceRepository
    repo = container.resolve(ServiceRepository)
    service_item = repo.get_by_id(service_id)
    if not service_item or service_item.company_id != company_id:
        raise HTTPException(status_code=404, detail="Service not found")

    try:
        return service.update_service(service_id, data.model_dump(exclude_unset=True))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))

@router.delete("/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_service(
    service_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(ServiceItemService)
    from app.repositories.service_repository import ServiceRepository
    repo = container.resolve(ServiceRepository)
    service_item = repo.get_by_id(service_id)
    if not service_item or service_item.company_id != company_id:
        raise HTTPException(status_code=404, detail="Service not found")

    service.delete_service(service_id)
