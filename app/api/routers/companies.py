from typing import Annotated, List
from fastapi import APIRouter, Depends

from app.api.dependencies import get_container, get_current_api_user
from app.api.schemas.company import CompanyResponse, CompanyUpdate, CompanyCreate
from app.core.di_container import DIContainer
from app.models.api_user import ApiUser
from app.repositories.api_user_repository import ApiUserRepository

router = APIRouter(tags=["Companies"])

@router.get("/", response_model=List[CompanyResponse])
def get_companies(
    api_user: Annotated[ApiUser, Depends(get_current_api_user)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """Get all companies the authenticated API user has access to."""
    api_user_repo = container.resolve(ApiUserRepository)
    companies = api_user_repo.get_authorized_companies(api_user.id)
    return companies

@router.post("/", response_model=CompanyResponse, status_code=201)
def create_company(
    company_data: CompanyCreate,
    api_user: Annotated[ApiUser, Depends(get_current_api_user)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """Create a new company for the authenticated API user."""
    from app.models.company import Company
    from app.repositories.company_repository import CompanyRepository
    
    company_repo = container.resolve(CompanyRepository)
    api_user_repo = container.resolve(ApiUserRepository)
    
    new_company = Company(**company_data.model_dump())
    created_company = company_repo.create(new_company)
    
    # Grant access to the creator
    api_user_repo.grant_company_access(api_user.id, created_company.id)
    
    return created_company

@router.put("/{company_id}", response_model=CompanyResponse)
def update_company(
    company_id: str,
    company_data: CompanyUpdate,
    api_user: Annotated[ApiUser, Depends(get_current_api_user)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """Update company settings."""
    api_user_repo = container.resolve(ApiUserRepository)
    if not api_user_repo.has_company_access(api_user.id, company_id):
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Not authorized to access this company")
    
    from app.repositories.company_repository import CompanyRepository
    company_repo = container.resolve(CompanyRepository)
    company = company_repo.get_by_id(company_id)
    if not company:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Company not found")
        
    update_dict = company_data.model_dump(exclude_unset=True)
    for key, value in update_dict.items():
        setattr(company, key, value)
        
    updated_company = company_repo.update(company)
    return updated_company

@router.delete("/{company_id}", status_code=204)
def delete_company(
    company_id: str,
    api_user: Annotated[ApiUser, Depends(get_current_api_user)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """Delete a company."""
    api_user_repo = container.resolve(ApiUserRepository)
    if not api_user_repo.has_company_access(api_user.id, company_id):
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Not authorized to access this company")
    
    from app.repositories.company_repository import CompanyRepository
    company_repo = container.resolve(CompanyRepository)
    company = company_repo.get_by_id(company_id)
    if not company:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Company not found")
        
    from app.services.company_service import CompanyService
    service = CompanyService(company_repo)
    service.hard_delete_company(company_id)
    return None

from fastapi import UploadFile, File
import os
import shutil

@router.post("/{company_id}/logo", response_model=CompanyResponse)
def upload_company_logo(
    company_id: str,
    api_user: Annotated[ApiUser, Depends(get_current_api_user)],
    container: Annotated[DIContainer, Depends(get_container)],
    file: UploadFile = File(...)
):
    """Upload and set the company logo."""
    from fastapi import HTTPException
    api_user_repo = container.resolve(ApiUserRepository)
    if not api_user_repo.has_company_access(api_user.id, company_id):
        raise HTTPException(status_code=403, detail="Not authorized to access this company")
        
    from app.repositories.company_repository import CompanyRepository
    company_repo = container.resolve(CompanyRepository)
    company = company_repo.get_by_id(company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
        
    # Save the file
    try:
        from app.config.app_config import AppConfig
        config = AppConfig.get_instance()
        upload_dir = config.paths.uploads_dir / "logos"
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        file_ext = os.path.splitext(file.filename)[1] if file.filename else ".png"
        filename = f"logo_{company_id}{file_ext}"
        file_path = upload_dir / filename
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        company.logo_path = str(file_path)
        updated_company = company_repo.update(company)
        return updated_company
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload logo: {str(e)}")

from fastapi.responses import FileResponse

@router.get("/{company_id}/logo")
def get_company_logo(
    company_id: str,
    api_user: Annotated[ApiUser, Depends(get_current_api_user)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """Get the company logo."""
    from fastapi import HTTPException
    api_user_repo = container.resolve(ApiUserRepository)
    if not api_user_repo.has_company_access(api_user.id, company_id):
        raise HTTPException(status_code=403, detail="Not authorized to access this company")
        
    from app.repositories.company_repository import CompanyRepository
    company_repo = container.resolve(CompanyRepository)
    company = company_repo.get_by_id(company_id)
    if not company or not company.logo_path or not os.path.exists(company.logo_path):
        raise HTTPException(status_code=404, detail="Logo not found")
        
    return FileResponse(company.logo_path)


from app.api.schemas.document_numbering import (
    NumberingPreviewRequest,
    NumberingPreviewResponse,
    NumberingApplyRequest,
    NumberingApplyResponse,
)
from app.services.document_numbering_service import DocumentNumberingService


@router.post("/{company_id}/numbering/preview", response_model=NumberingPreviewResponse)
def preview_document_numbering(
    company_id: str,
    payload: NumberingPreviewRequest,
    api_user: Annotated[ApiUser, Depends(get_current_api_user)],
    container: Annotated[DIContainer, Depends(get_container)],
):
    """Simulate and preview document numbering format conversion for existing documents."""
    api_user_repo = container.resolve(ApiUserRepository)
    if not api_user_repo.has_company_access(api_user.id, company_id):
        raise HTTPException(status_code=403, detail="Not authorized to access this company")

    from app.repositories.company_repository import CompanyRepository
    session = container.resolve(CompanyRepository)._session
    service = DocumentNumberingService(session)
    try:
        return service.preview_conversion(company_id, payload)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{company_id}/numbering/apply", response_model=NumberingApplyResponse)
def apply_document_numbering(
    company_id: str,
    payload: NumberingApplyRequest,
    api_user: Annotated[ApiUser, Depends(get_current_api_user)],
    container: Annotated[DIContainer, Depends(get_container)],
):
    """Atomically apply document numbering format conversion to existing documents."""
    api_user_repo = container.resolve(ApiUserRepository)
    if not api_user_repo.has_company_access(api_user.id, company_id):
        raise HTTPException(status_code=403, detail="Not authorized to access this company")

    from app.repositories.company_repository import CompanyRepository
    session = container.resolve(CompanyRepository)._session
    service = DocumentNumberingService(session)
    try:
        return service.apply_conversion(company_id, payload, user_id=api_user.id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

