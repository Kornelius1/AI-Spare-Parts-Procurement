from fastapi import APIRouter

from app.core.database import check_database_connection

router = APIRouter(
    prefix="/health",
    tags=["Health"],
)


@router.get("")
def health_check() -> dict[str, str]:
    database_connected = check_database_connection()

    return {
        "status": "ok",
        "service": "AI Spare Parts Procurement",
        "database": (
            "connected"
            if database_connected
            else "disconnected"
        ),
    }