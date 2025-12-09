import type {
  ApiError,
  ProcessImageRequest,
  ProcessImageResponse,
} from "@/types";

// POST request to the backend to process the image (includes quality check)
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
