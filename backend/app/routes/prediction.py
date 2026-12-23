
import os
import tempfile

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.services.image_classifier import RiceDiseaseClassifier


router = APIRouter(
    prefix="/prediction",
    tags=["Disease Prediction"]
)


# Load the classifier only when the first prediction is requested.
classifier = None


def get_classifier():

    global classifier

    if classifier is None:
        classifier = RiceDiseaseClassifier()

    return classifier


@router.post("/predict")
async def predict_disease(file: UploadFile = File(...)):

    # Validate the uploaded file type.
    if file.content_type not in [
        "image/jpeg",
        "image/png",
        "image/jpg"
    ]:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, JPEG, and PNG images are supported."
        )

    temp_image_path = None

    try:

        # Read the uploaded image.
        image_bytes = await file.read()

        if not image_bytes:
            raise HTTPException(
                status_code=400,
                detail="Uploaded image is empty."
            )

        # Save temporarily because the classifier accepts an image path.
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".jpg"
        ) as temp_file:

            temp_file.write(image_bytes)
            temp_image_path = temp_file.name

        # Get the trained classifier.
        model = get_classifier()

        # Generate prediction.
        result = model.predict(temp_image_path)

        return result

    except HTTPException:
        raise

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Image prediction failed: {str(error)}"
        )

    finally:

        # Remove the temporary image after prediction.
        if temp_image_path and os.path.exists(temp_image_path):
            os.remove(temp_image_path)
