import type {
  ApiError,
  ModelVersion,
  ModelPerformance,
  TrainingUploadResponse,
  TrainingStatusResponse,
  RetrainResponse,
  AcceptModelResponse,
  ReloadModelResponse,
} from "@/types";

/**
 * Fetch model registry entries for admin users.
 */
export const getAdminModels = async (
  userId: string
): Promise<ModelVersion[]> => {
  const response = await fetch(
    `/api/admin/models/?userId=${encodeURIComponent(userId)}`,
    {
      method: "GET",
      headers: { "Content-Type": "application/json" },
    }
  );

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(
      errorData.error || `Failed to load models (${response.status})`
    );
  }

  return response.json();
};

/**
 * Activate a specific model version.
 */
export const activateModel = async (
  userId: string,
  versionId: string
): Promise<{ message: string; versionId: string; status: string }> => {
  const response = await fetch(
    `/api/admin/models/activate/?userId=${encodeURIComponent(userId)}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ version_id: versionId }),
    }
  );

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(
      errorData.error || `Failed to activate model (${response.status})`
    );
  }

  return response.json();
};

/**
 * Rollback to the previous model version.
 */
export const rollbackModel = async (
  userId: string
): Promise<{
  message: string;
  previousVersionId: string;
  previousStatus: string;
}> => {
  const response = await fetch(
    `/api/admin/models/rollback/?userId=${encodeURIComponent(userId)}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    }
  );

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(
      errorData.error || `Failed to rollback (${response.status})`
    );
  }

  return response.json();
};

/**
 * Fetch model performance metrics for comparison.
 */
export const getModelPerformance = async (userId: string): Promise<ModelPerformance[]> => {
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

/**
 * Upload training images for a species.
 */
export const uploadTrainingImages = async (
  userId: string,
  speciesName: string,
  files: File[]
): Promise<TrainingUploadResponse> => {
  const formData = new FormData();
  formData.append("userId", userId);
  formData.append("speciesName", speciesName);
  files.forEach((file) => formData.append("files", file));

  const response = await fetch("/api/admin/training/upload/", {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(errorData.error || `Upload failed (${response.status})`);
  }

  return response.json();
};

/**
 * Get training status (pending species and images).
 */
export const getTrainingStatus = async (
  userId: string
): Promise<TrainingStatusResponse> => {
  const response = await fetch(
    `/api/admin/training/status/?userId=${encodeURIComponent(userId)}`,
    {
      method: "GET",
      headers: { "Content-Type": "application/json" },
    }
  );

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(
      errorData.error || `Failed to get status (${response.status})`
    );
  }

  return response.json();
};

/**
 * Trigger model retraining.
 */
export const triggerRetrain = async (
  userId: string
): Promise<RetrainResponse> => {
  const response = await fetch(
    `/api/admin/training/retrain/?userId=${encodeURIComponent(userId)}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    }
  );

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(errorData.error || `Retrain failed (${response.status})`);
  }

  return response.json();
};

/**
 * Accept (promote) experimental model to production.
 */
export const acceptModel = async (
  userId: string
): Promise<AcceptModelResponse> => {
  const response = await fetch(
    `/api/admin/training/accept/?userId=${encodeURIComponent(userId)}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    }
  );

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(errorData.error || `Accept failed (${response.status})`);
  }

  return response.json();
};

/**
 * Manually reload the ML model.
 */
export const reloadModel = async (
  userId: string
): Promise<ReloadModelResponse> => {
  const response = await fetch(
    `/api/admin/model/reload/?userId=${encodeURIComponent(userId)}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    }
  );

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(errorData.error || `Reload failed (${response.status})`);
  }

  return response.json();
};

/**
 * Trigger evaluation for a specific model version.
 */
export const evaluateModel = async (
  userId: string,
  versionId: string
): Promise<{ message: string; versionId: string; status: string }> => {
  const response = await fetch(
    `/api/admin/models/${versionId}/evaluate/?userId=${encodeURIComponent(userId)}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    }
  );

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(
      errorData.error || `Evaluation failed (${response.status})`
    );
  }

  return response.json();
};

/**
 * Trigger evaluation for all models without scores.
 */
export const evaluateAllModels = async (
  userId: string
): Promise<{ message: string; count: number; versions: string[] }> => {
  const response = await fetch(
    `/api/admin/models/evaluate-all/?userId=${encodeURIComponent(userId)}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
    }
  );

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(
      errorData.error || `Evaluation failed (${response.status})`
    );
  }

  return response.json();
};
