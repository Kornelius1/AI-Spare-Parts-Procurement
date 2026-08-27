from fastapi import APIRouter

router = APIRouter(
    prefix="/analyses",
    tags=["Analyses"],
)


@router.post("")
def create_analysis():
    return {
        "message": "Analysis created",
    }


@router.get("")
def get_analyses():
    return {
        "message": "Analysis list",
    }


@router.get("/{analysis_id}")
def get_analysis(analysis_id: int):
    return {
        "message": "Analysis detail",
        "id": analysis_id,
    }