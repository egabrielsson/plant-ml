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

/**
 * Activate a specific model version.
 */
export const activateModel = async (userId: string, versionId: string): Promise<{ message: string; versionId: string; status: string }> => {
  const response = await fetch(`/api/admin/models/activate/?userId=${encodeURIComponent(userId)}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ version_id: versionId }),
  });

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(errorData.error || `Failed to activate model (${response.status})`);
  }

  return response.json();
};

/**
 * Rollback to the previous model version.
 */
export const rollbackModel = async (userId: string): Promise<{ message: string; previousVersionId: string; previousStatus: string }> => {
  const response = await fetch(`/api/admin/models/rollback/?userId=${encodeURIComponent(userId)}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
  });

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(errorData.error || `Failed to rollback (${response.status})`);
  }

  return response.json();
};

export const getModelPerformance = async (userId: string): Promise<import("@/types").ModelPerformance[]> => {
  const response = await fetch(`/api/admin/models/performance/?userId=${encodeURIComponent(userId)}`, {
    method: "GET",
    headers: { "Content-Type": "application/json" },
  });

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(errorData.error || `Failed to load performance metrics (${response.status})`);
  }

  return response.json();
};

