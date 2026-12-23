
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_PATH = PROJECT_ROOT / "backend"

sys.path.insert(0, str(BACKEND_PATH))

from app.services.disease_information_service import (
    DiseaseInformationService
)

from app.services.disease_mapper import DiseaseMapper


def main():

    # Test Brown Spot first.
    predicted_class = "Bacterial_Leaf_Blight"

    disease_mapping = DiseaseMapper.map_disease(
        predicted_class
    )

    service = DiseaseInformationService()

    result = service.generate_disease_information(
        disease_name=disease_mapping["disease_name"],
        document_id=disease_mapping["document_id"]
    )

    print("\n" + "=" * 60)
    print("DISEASE INFORMATION")
    print("=" * 60)

    print("Disease:", result["disease"])

    print("\nGenerated Information:\n")

    print(result["information"])


if __name__ == "__main__":
    main()
