
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_PATH = PROJECT_ROOT / "backend"

sys.path.insert(0, str(BACKEND_PATH))

from app.services.disease_mapper import DiseaseMapper


def main():

    test_classes = [
        "Brown_Spot",
        "Bacterial_Leaf_Blight",
        "Healthy"
    ]

    for predicted_class in test_classes:

        result = DiseaseMapper.map_disease(predicted_class)

        print(f"\nPredicted class: {predicted_class}")
        print("Mapped result:", result)


if __name__ == "__main__":
    main()
