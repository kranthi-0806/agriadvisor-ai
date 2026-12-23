
"use client";

import Link from "next/link";
import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const API_BASE_URL = "https://agriadvisor-backend-dufx.onrender.com";

type PredictionResult = {
  disease: string;
  confidence: number;
  probabilities: Record<string, number>;
};

type DiseaseInformation = {
  disease: string;
  is_healthy: boolean;
  information: string;
};

export default function DiseaseDetection() {

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);

  const [prediction, setPrediction] = useState<PredictionResult | null>(null);

  const [diseaseInfo, setDiseaseInfo] =
    useState<DiseaseInformation | null>(null);

  const [loading, setLoading] = useState(false);
  const [infoLoading, setInfoLoading] = useState(false);

  const [error, setError] = useState("");
  const [infoError, setInfoError] = useState("");

  // Handle image selection.
  const handleImageChange = (
    event: React.ChangeEvent<HTMLInputElement>
  ) => {

    const file = event.target.files?.[0];

    if (!file) return;

    if (!["image/jpeg", "image/png"].includes(file.type)) {
      setError("Please select a JPG, JPEG, or PNG image.");
      return;
    }

    // Release the previous preview URL.
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
    }

    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));

    // Clear previous results.
    setPrediction(null);
    setDiseaseInfo(null);

    setError("");
    setInfoError("");
  };

  // Send the selected image to the prediction API.
  const predictDisease = async () => {

    if (!selectedFile) {
      setError("Please select an image first.");
      return;
    }

    setLoading(true);
    setError("");

    setPrediction(null);
    setDiseaseInfo(null);
    setInfoError("");

    try {

      const formData = new FormData();

      formData.append("file", selectedFile);

      const response = await fetch(
        `${API_BASE_URL}/prediction/predict`,
        {
          method: "POST",
          body: formData,
        }
      );

      if (!response.ok) {

        const errorData = await response.json();

        throw new Error(
          errorData.detail || "Prediction failed."
        );
      }

      const data: PredictionResult = await response.json();

      setPrediction(data);

    } catch (err) {

      console.error("Prediction error:", err);

      setError(
        err instanceof Error
          ? err.message
          : "Unable to connect to the prediction server."
      );

    } finally {

      setLoading(false);

    }
  };

  // Retrieve disease information only when the user clicks the button.
  const getDiseaseInformation = async () => {

    if (!prediction) return;

    setInfoLoading(true);
    setInfoError("");
    setDiseaseInfo(null);

    try {

      const response = await fetch(
        `${API_BASE_URL}/disease/${prediction.disease}`
      );

      if (!response.ok) {

        const errorData = await response.json();

        throw new Error(
          errorData.detail ||
          "Unable to retrieve disease information."
        );
      }

      const data: DiseaseInformation = await response.json();

      setDiseaseInfo(data);

    } catch (err) {

      console.error("Disease information error:", err);

      setInfoError(
        err instanceof Error
          ? err.message
          : "Unable to retrieve disease information."
      );

    } finally {

      setInfoLoading(false);

    }
  };

  return (

    <main className="min-h-screen bg-gray-100 p-6">

      <div className="max-w-3xl mx-auto">

        {/* Page Navigation */}
        <nav className="flex justify-center gap-3 mb-8">

          <Link
            href="/"
            className="px-5 py-2.5 rounded-lg bg-white
              text-green-800 border border-green-700
              font-semibold hover:bg-green-50 transition"
          >
            Chatbot
          </Link>

          <Link
            href="/disease-detection"
            aria-current="page"
            className="px-5 py-2.5 rounded-lg bg-green-700
              text-white font-semibold shadow-sm
              hover:bg-green-800 transition"
          >
            Disease Detection
          </Link>

        </nav>

        {/* Page Heading */}
        <h1 className="text-3xl font-bold text-green-800 text-center">
          Rice Disease Detection
        </h1>

        <p className="text-gray-600 text-center mt-3">
          Upload a rice leaf image to identify possible diseases.
        </p>

        {/* Image Upload Section */}
        <div className="bg-white rounded-xl shadow-sm p-6 mt-8">

          <label className="block text-gray-800 font-semibold mb-3">
            Upload Rice Leaf Image
          </label>

          <input
            type="file"
            accept="image/jpeg,image/png"
            onChange={handleImageChange}
            className="block w-full text-sm text-gray-600
              file:mr-4 file:py-2 file:px-4
              file:rounded-lg file:border-0
              file:bg-green-700 file:text-white
              hover:file:bg-green-800"
          />

          {/* Upload Error */}
          {error && (
            <p className="text-red-600 text-sm mt-3">
              {error}
            </p>
          )}

          {/* Image Preview */}
          {previewUrl && (
            <div className="mt-6">

              <h2 className="font-semibold text-gray-800 mb-3">
                Selected Image
              </h2>

              <img
                src={previewUrl}
                alt="Selected rice leaf"
                className="max-h-80 mx-auto rounded-lg border object-contain"
              />

              <p className="text-sm text-gray-500 text-center mt-2">
                {selectedFile?.name}
              </p>

            </div>
          )}

          {/* Prediction Button */}
          <button
            onClick={predictDisease}
            disabled={!selectedFile || loading}
            className="w-full mt-6 bg-green-700 text-white
              py-3 rounded-lg font-semibold
              hover:bg-green-800 disabled:opacity-50"
          >
            {loading
              ? "Analyzing Image..."
              : "Predict Disease"}
          </button>

        </div>

        {/* Prediction Result */}
        {prediction && (

          <div className="bg-white rounded-xl shadow-sm p-6 mt-6">

            <h2 className="text-xl font-bold text-gray-800">
              Prediction Result
            </h2>

            <p className="text-lg font-semibold text-green-700 mt-4">
              {prediction.disease.replaceAll("_", " ")}
            </p>

            <p className="text-gray-600 mt-2">
              Confidence: {prediction.confidence}%
            </p>

            {/* Class Probabilities */}
            <h3 className="font-semibold text-gray-800 mt-6 mb-3">
              Class Probabilities
            </h3>

            {Object.entries(prediction.probabilities).map(
              ([disease, probability]) => (

                <div key={disease} className="mb-4">

                  <div className="flex justify-between text-sm mb-1">

                    <span className="text-gray-700">
                      {disease.replaceAll("_", " ")}
                    </span>

                    <span className="font-semibold text-gray-800">
                      {probability}%
                    </span>

                  </div>

                  <div className="w-full bg-gray-200 rounded-full h-3">

                    <div
                      className="bg-green-600 h-3 rounded-full"
                      style={{
                        width: `${probability}%`
                      }}
                    />

                  </div>

                </div>

              )
            )}

          </div>

        )}

        {/* Disease Information Section */}
        {prediction && prediction.disease !== "Healthy" && (

          <div className="mt-6">

            {/* View Disease Information Button */}
            <button
              onClick={getDiseaseInformation}
              disabled={infoLoading}
              className="w-full bg-blue-700 text-white
                py-3 rounded-lg font-semibold
                hover:bg-blue-800 disabled:opacity-50"
            >
              {infoLoading
                ? "Retrieving Disease Information..."
                : "View Disease Information"}
            </button>

            {/* Disease Information Error */}
            {infoError && (
              <p className="text-red-600 text-sm mt-3">
                {infoError}
              </p>
            )}

            {/* RAG Generated Disease Information */}
            {diseaseInfo && (

              <div className="bg-white rounded-xl shadow-sm p-6 mt-6">

                <h2 className="text-xl font-bold text-green-800 mb-4">
                  {diseaseInfo.disease}
                </h2>

                <div className="prose prose-sm max-w-none
                  !text-gray-800
                  prose-headings:!text-gray-900
                  prose-p:!text-gray-800
                  prose-li:!text-gray-800
                  prose-strong:!text-gray-900
                  prose-table:!text-gray-800
                  prose-th:!text-gray-900
                  prose-td:!text-gray-800
                  prose-a:!text-blue-700">

                  <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {diseaseInfo.information}
                  </ReactMarkdown>

                </div>

              </div>

            )}

          </div>

        )}

        {/* Healthy Prediction Message */}
        {prediction && prediction.disease === "Healthy" && (

          <div className="bg-green-50 border border-green-200
            rounded-xl p-5 mt-6">

            <h2 className="text-lg font-semibold text-green-800">
              Your rice leaf is predicted as Healthy.
            </h2>

            <p className="text-sm text-green-700 mt-2">
              No disease information is required for this prediction.
            </p>

          </div>

        )}

      </div>

    </main>

  );
}
