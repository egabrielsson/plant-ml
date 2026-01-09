import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getAdminModels, activateModel, rollbackModel, getModelPerformance, evaluateModel, evaluateAllModels } from "@/api/admin";
import type { ModelVersion, ModelPerformance } from "@/types";

/**
 * Hook to retrieve model registry entries for the current admin user.
 */
export const useAdminModels = () => {
  const userId = localStorage.getItem("userId");

  return useQuery<ModelVersion[], Error>({
    queryKey: ["admin-models", userId],
    queryFn: async () => {
      if (!userId || userId.length !== 16) {
        throw new Error("User ID not found or invalid. Please log in first.");
      }
      return getAdminModels(userId);
    },
    enabled: !!userId,
  });
};

/**
 * Hook to activate a model version.
 */
export const useActivateModel = () => {
  const queryClient = useQueryClient();
  const userId = localStorage.getItem("userId") || "";

  return useMutation({
    mutationFn: (versionId: string) => activateModel(userId, versionId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin-models", userId] });
    },
  });
};

/**
 * Hook to rollback to the previous model version.
 */
export const useRollbackModel = () => {
  const queryClient = useQueryClient();
  const userId = localStorage.getItem("userId") || "";

  return useMutation({
    mutationFn: () => rollbackModel(userId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin-models", userId] });
    },
  });
};

export const useModelPerformance = () => {
  const userId = localStorage.getItem("userId");

  return useQuery<ModelPerformance[], Error>({
    queryKey: ["model-performance", userId],
    queryFn: async () => {
      if (!userId || userId.length !== 16) {
        throw new Error("User ID not found or invalid. Please log in first.");
      }
      return getModelPerformance(userId);
    },
    enabled: !!userId,
  });
};

/**
 * Hook to trigger model evaluation.
 */
export const useEvaluateModel = () => {
  const queryClient = useQueryClient();
  const userId = localStorage.getItem("userId") || "";

  return useMutation({
    mutationFn: (versionId: string) => evaluateModel(userId, versionId),
    onSuccess: () => {
      // Refetch performance data after a delay (evaluation runs in background)
      setTimeout(() => {
        queryClient.invalidateQueries({ queryKey: ["model-performance", userId] });
        queryClient.invalidateQueries({ queryKey: ["admin-models", userId] });
      }, 5000);
    },
  });
};

/**
 * Hook to trigger evaluation for all models without scores.
 */
export const useEvaluateAllModels = () => {
  const queryClient = useQueryClient();
  const userId = localStorage.getItem("userId") || "";

  return useMutation({
    mutationFn: () => evaluateAllModels(userId),
    onSuccess: () => {
      // Poll for results every 10s
      const pollInterval = setInterval(() => {
        queryClient.invalidateQueries({ queryKey: ["model-performance", userId] });
        queryClient.invalidateQueries({ queryKey: ["admin-models", userId] });
      }, 10000);
      // Stop after 10 minutes
      setTimeout(() => clearInterval(pollInterval), 600000);
    },
  });
};
