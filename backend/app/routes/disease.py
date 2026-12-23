
from fastapi import APIRouter, HTTPException

from app.services.disease_mapper import DiseaseMapper
from app.services.disease_information_service import (
    DiseaseInformationService
)


router = APIRouter(
    prefix="/disease",
    tags=["Disease Information"]
)


# Initialize the service only when needed.
disease_information_service = None


def get_disease_information_service():

    global disease_information_service

    if disease_information_service is None:
        disease_information_service = DiseaseInformationService()

    return disease_information_service


@router.get("/{predicted_class}")
def get_disease_information(predicted_class: str):

    try:

        # Map classifier prediction to disease information.
        disease = DiseaseMapper.map_disease(predicted_class)

        # Healthy plants do not need disease information.
        if disease["is_healthy"]:
            return {
                "disease": disease["disease_name"],
                "is_healthy": True,
                "information": (
                    "The classifier predicted a healthy rice leaf. "
                    "Disease information is not required."
                )
            }

        # Generate disease information from the verified PDF knowledge.
        service = get_disease_information_service()

        result = service.generate_disease_information(
            disease_name=disease["disease_name"],
            document_id=disease["document_id"]
        )

        return {
            "disease": result["disease"],
            "is_healthy": False,
            "information": result["information"]
        }

    except ValueError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except RuntimeError as error:

        raise HTTPException(
            status_code=502,
            detail=str(error)
        )
