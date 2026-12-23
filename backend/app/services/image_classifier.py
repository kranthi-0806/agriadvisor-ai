
import json
from pathlib import Path

import numpy as np
import tensorflow as tf
from PIL import Image


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[3]

MODEL_PATH = PROJECT_ROOT / "trained_model" / "rice_efficientnetb0.keras"
CLASS_NAMES_PATH = PROJECT_ROOT / "trained_model" / "class_names.json"


class RiceDiseaseClassifier:

    def __init__(self):
        import tensorflow as tf
        print("Loading Rice Disease Classification Model...")

        # Load trained model only once
        self.model = tf.keras.models.load_model(
            MODEL_PATH,
            compile=False
        )

        # Load class names
        with open(CLASS_NAMES_PATH, "r") as file:
            self.class_names = json.load(file)

        print("Rice Disease Model Loaded Successfully!")
        print("Classes:", self.class_names)

    def predict(self, image_path):

        # Read image
        img = Image.open(image_path).convert("RGB")

        # Resize image
        img = img.resize((224, 224))

        # Convert to NumPy array
        img_array = np.array(img, dtype=np.float32)

        # Add batch dimension
        img_array = np.expand_dims(img_array, axis=0)

        # Predict
        predictions = self.model.predict(
            img_array,
            verbose=0
        )[0]

        predicted_index = int(np.argmax(predictions))

        disease = self.class_names[predicted_index]

        confidence = float(predictions[predicted_index] * 100)

        # All class probabilities
        probabilities = {
            name: float(score * 100)
            for name, score in zip(
                self.class_names,
                predictions
            )
        }

        return {
            "disease": disease,
            "confidence": round(confidence, 2),
            "probabilities": {
                name: round(score, 2)
                for name, score in probabilities.items()
            }
        }
