import type {
  ApiError,
  ProcessImageRequest,
  ProcessImageResponse,
  MyPredictionsResponse,
} from "@/types";

// POST request to the backend to process the image (includes quality check)
export const processImage = async (
  data: ProcessImageRequest
): Promise<ProcessImageResponse> => {
  const response = await fetch("/api/process-image/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(errorData.error || "Failed to process image");
  }

  return response.json();
};

// POST request to the backend to predict plant species
export const predictPlant = async (
  file: File,
  userId: string
): Promise<any> => {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("userId", userId);

  const response = await fetch("/api/predict/", {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const errorData = await response.json();
    throw new Error(errorData.error || "Failed to predict plant");
  }

  return response.json();
};

// GET request to retrieve all predictions for a user
export const getMyPredictions = async (
  userId: string
): Promise<MyPredictionsResponse> => {
  const response = await fetch(`/api/my-predictions/?userId=${userId}`, {
    method: "GET",
  });

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(errorData.error || "Failed to fetch predictions");
  }

  return response.json();
};

// GET public stats for landing page (no auth required)
export const getPublicStats = async (): Promise<{
  accuracy: number;
  f1_score: number;
  species_count: number;
}> => {
  const response = await fetch("/api/stats/", {
    method: "GET",
  });

  if (!response.ok) {
    // Return defaults on error
    return { accuracy: 82.5, f1_score: 80.0, species_count: 1081 };
  }

  return response.json();
};
