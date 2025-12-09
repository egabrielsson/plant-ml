import type {
  ApiError,
  ProcessImageRequest,
  ProcessImageResponse,
  CheckQualityRequest,
  CheckQualityResponse,
} from "@/types";

// POST request to the backend to process the image
export const processImage = async (data: ProcessImageRequest): Promise<ProcessImageResponse> => {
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

// POST request to check image quality
export const checkImageQuality = async (data: CheckQualityRequest): Promise<CheckQualityResponse> => {
  const response = await fetch("/api/check-quality/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(errorData.error || "Failed to check image quality");
  }

  return response.json();
};
