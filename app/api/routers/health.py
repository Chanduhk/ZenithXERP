from fastapi import APIRouter
from app.core.constants import AppConstants

router = APIRouter(tags=["Health"])

@router.get("/health")
def health_check():
    return {
        "status": "ok",
        "app": AppConstants.APP_NAME,
        "version": AppConstants.VERSION_STRING,
    }
