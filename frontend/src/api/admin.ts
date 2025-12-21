import type { ApiError, ModelVersion } from "@/types";

/**
 * Fetch model registry entries for admin users.
 */
export const getAdminModels = async (userId: string): Promise<ModelVersion[]> => {
  const response = await fetch(`/api/admin/models/?userId=${encodeURIComponent(userId)}`, {
    method: "GET",
    headers: { "Content-Type": "application/json" },
  });

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(errorData.error || `Failed to load models (${response.status})`);
  }

  return response.json();
};
