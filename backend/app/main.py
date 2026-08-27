from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from app.api.router import api_router
from app.core.config import settings

app = FastAPI(
    title=settings.app_name,
    description="Ekstraksi data quotation dari PDF/XLSX, normalisasi part, validasi, dan OCR.",
    version="1.0.0",
    contact={
        "name": "Kornelius Jonathan",
        "email": "Korneliusjonathan31@gmail.com",
    },
    license_info={
        "name": "MIT",
    },
    debug=settings.debug,
)

@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/docs")

app.include_router(
    api_router,
    prefix=settings.api_v1_prefix,
)