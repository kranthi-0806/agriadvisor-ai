
import sys
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / "backend" / ".env")

from backend.app.services.disease_information_service import (
    DiseaseInformationService
)


def main():

    print("=" * 60)
    print("DISEASE INFORMATION GENERATION TEST")
    print("=" * 60)

    service = DiseaseInformationService()

    print("\nGenerating Brown Spot disease information...")

    result = service.generate_disease_information(
    disease_name="Bacterial Leaf Blight",
    document_id="rice_bacterial_leaf_blight_verified_knowledge_base"
)

    print("\n" + "=" * 60)
    print("DISEASE:", result["disease"])
    print("=" * 60)

    print("\nGENERATED INFORMATION:\n")

    print(result["information"])

    print("\n" + "=" * 60)
    print("GENERATION TEST COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    main()
