from fastapi import APIRouter

router = APIRouter(
    prefix="/recommendations",
    tags=["Recommendations"],
)


@router.get("/{analysis_id}")
def get_recommendations(analysis_id: int):
    return {
        "message": "Recommendation list",
        "analysis_id": analysis_id,
    }