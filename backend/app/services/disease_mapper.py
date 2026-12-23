
class DiseaseMapper:

    DISEASE_MAPPING = {
        "Brown_Spot": {
            "disease_name": "Brown Spot",
            "document_id": "brown_spot_rice",
            "is_healthy": False
        },

        "Bacterial_Leaf_Blight": {
            "disease_name": "Bacterial Leaf Blight",
            "document_id": "rice_bacterial_leaf_blight_verified_knowledge_base",
            "is_healthy": False
        },

        "Healthy": {
            "disease_name": "Healthy",
            "document_id": None,
            "is_healthy": True
        }
    }

    @classmethod
    def map_disease(cls, predicted_class):

        result = cls.DISEASE_MAPPING.get(predicted_class)

        if result is None:
            raise ValueError(
                f"Unknown disease class: {predicted_class}"
            )

        return result.copy()
