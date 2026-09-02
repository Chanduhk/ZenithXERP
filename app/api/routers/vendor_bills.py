from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
import io

from app.api.dependencies import get_container, get_company_context
from app.api.schemas.vendor_bill import (
    VendorBillCreate, 
    VendorBillUpdate, 
    VendorBillResponse,
    VendorPaymentCreate,
    VendorPaymentResponse
)
from app.api.schemas.pagination import PaginatedResponse
from app.core.di_container import DIContainer
from app.core.exceptions import ValidationError, IntegrityError, EntityNotFoundError
from app.services.inventory_service import InventoryService
from app.services.pdf_service import PDFService

router = APIRouter(tags=["Vendor Bills"])

@router.get("/", response_model=PaginatedResponse[VendorBillResponse])
def get_vendor_bills(
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
    page: int = 1,
    per_page: int = 25,
    search: str = "",
    vendor_id: str = "",
):
    service = container.resolve(InventoryService)

    if vendor_id:
        # Exact vendor filter — returns ALL bills for that vendor regardless of payment status
        all_bills = service.get_vendor_bills(company_id, vendor_id)
    else:
        # Free-text search on bill_number / vendor name / reference
        all_bills = service.search_vendor_bills(company_id, search)

    total = len(all_bills)
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page

    paginated_items = all_bills[start_idx:end_idx]

    return PaginatedResponse(
        items=paginated_items,
        total=total,
        page=page,
        per_page=per_page,
        pages=(total + per_page - 1) // per_page if per_page else 1
    )

@router.get("/{bill_id}", response_model=VendorBillResponse)
def get_vendor_bill(
    bill_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(InventoryService)
    try:
        bill = service.get_vendor_bill(bill_id)
        if bill.company_id != company_id:
            raise HTTPException(status_code=404, detail="Vendor bill not found")
        return bill
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Vendor bill not found")

@router.post("/", response_model=VendorBillResponse, status_code=status.HTTP_201_CREATED)
def create_vendor_bill(
    data: VendorBillCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(InventoryService)
    try:
        return service.create_vendor_bill(company_id, data.model_dump(exclude_unset=True))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except IntegrityError as e:
        raise HTTPException(status_code=409, detail=str(e))

@router.put("/{bill_id}", response_model=VendorBillResponse)
def update_vendor_bill(
    bill_id: str,
    data: VendorBillUpdate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(InventoryService)
    try:
        bill = service.get_vendor_bill(bill_id)
        if bill.company_id != company_id:
            raise HTTPException(status_code=404, detail="Vendor bill not found")
            
        return service.update_vendor_bill(bill_id, data.model_dump(exclude_unset=True))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Vendor bill not found")

@router.delete("/{bill_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_vendor_bill(
    bill_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(InventoryService)
    try:
        bill = service.get_vendor_bill(bill_id)
        if bill.company_id != company_id:
            raise HTTPException(status_code=404, detail="Vendor bill not found")
            
        service.delete_vendor_bill(bill_id)
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Vendor bill not found")

@router.post("/preview", response_model=VendorBillResponse)
def preview_vendor_bill(
    data: VendorBillCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Calculate and return the vendor bill preview without saving it to the database.
    """
    service = container.resolve(InventoryService)
    try:
        return service.build_preview_vendor_bill(company_id, data.model_dump(exclude_unset=True))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))

@router.post("/{bill_id}/payments", response_model=VendorPaymentResponse)
def record_vendor_payment(
    bill_id: str,
    data: VendorPaymentCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(InventoryService)
    try:
        bill = service.get_vendor_bill(bill_id)
        if bill.company_id != company_id:
            raise HTTPException(status_code=404, detail="Vendor bill not found")
            
        return service.record_vendor_payment(bill_id, data.model_dump(exclude_unset=True))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Vendor bill not found")

@router.get("/{bill_id}/payments", response_model=list[VendorPaymentResponse])
def get_vendor_payments(
    bill_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    service = container.resolve(InventoryService)
    try:
        bill = service.get_vendor_bill(bill_id)
        if bill.company_id != company_id:
            raise HTTPException(status_code=404, detail="Vendor bill not found")
            
        return service.get_payments_for_bill(bill_id)
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Vendor bill not found")

@router.get("/{bill_id}/pdf")
def get_vendor_bill_pdf(
    bill_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    inventory_service = container.resolve(InventoryService)
    pdf_service = container.resolve(PDFService)
    
    from app.services.company_service import CompanyService
    company_service = container.resolve(CompanyService)
    
    try:
        bill = inventory_service.get_vendor_bill_for_print(bill_id)
        if bill.company_id != company_id:
            raise HTTPException(status_code=404, detail="Vendor bill not found")
            
        company = company_service.get_company(company_id)
        
        pdf_path = pdf_service.generate_vendor_bill_pdf(bill, company)
        
        with open(pdf_path, "rb") as f:
            pdf_bytes = f.read()
            
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={"Content-Disposition": f'inline; filename="VendorBill_{bill.bill_number}.pdf"'}
        )
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Vendor bill not found")
