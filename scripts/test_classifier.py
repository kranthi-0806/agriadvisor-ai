
import sys
from pathlib import Path

# Project root
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Add backend directory to Python import path
BACKEND_PATH = PROJECT_ROOT / "backend"
sys.path.insert(0, str(BACKEND_PATH))

from app.services.image_classifier import RiceDiseaseClassifier


IMAGE_PATH = PROJECT_ROOT / "test_images" / "leaf.jpg"


def main():

    if not IMAGE_PATH.exists():
        print("Test image not found:", IMAGE_PATH)
        return

    classifier = RiceDiseaseClassifier()

    result = classifier.predict(IMAGE_PATH)

    print("\n========== CLASSIFICATION RESULT ==========")

    print("Disease:", result["disease"])
    print("Confidence:", result["confidence"], "%")

    print("\nClass Probabilities:")

    for disease, probability in result["probabilities"].items():
        print(f"{disease}: {probability}%")


if __name__ == "__main__":
    main()
