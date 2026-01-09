import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  uploadTrainingImages,
  getTrainingStatus,
  triggerRetrain,
  acceptModel,
  reloadModel,
} from "@/api/admin";
import type {
  TrainingStatusResponse,
  TrainingUploadResponse,
  RetrainResponse,
  AcceptModelResponse,
  ReloadModelResponse,
} from "@/types";

/**
 * Hook to get training status (pending species and images).
 */
export const useTrainingStatus = () => {
  const userId = localStorage.getItem("userId");

  return useQuery<TrainingStatusResponse, Error>({
    queryKey: ["training-status", userId],
    queryFn: async () => {
      if (!userId || userId.length !== 16) {
        throw new Error("User ID not found or invalid.");
      }
      return getTrainingStatus(userId);
    },
    enabled: !!userId,
    refetchInterval: 10000,
  });
};

/**
 * Hook to upload training images.
 */
export const useUploadTrainingImages = () => {
  const queryClient = useQueryClient();
  const userId = localStorage.getItem("userId") || "";

  return useMutation<
    TrainingUploadResponse,
    Error,
    { speciesName: string; files: File[] }
  >({
    mutationFn: ({ speciesName, files }) =>
      uploadTrainingImages(userId, speciesName, files),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["training-status", userId] });
    },
  });
};

/**
 * Hook to trigger model retraining.
 */
export const useTriggerRetrain = () => {
  const queryClient = useQueryClient();
  const userId = localStorage.getItem("userId") || "";

  return useMutation<RetrainResponse, Error>({
    mutationFn: () => triggerRetrain(userId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["training-status", userId] });
      queryClient.invalidateQueries({ queryKey: ["admin-models", userId] });
    },
  });
};

/**
 * Hook to accept (promote) experimental model.
 */
export const useAcceptModel = () => {
  const queryClient = useQueryClient();
  const userId = localStorage.getItem("userId") || "";

  return useMutation<AcceptModelResponse, Error>({
    mutationFn: () => acceptModel(userId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["training-status", userId] });
      queryClient.invalidateQueries({ queryKey: ["admin-models", userId] });
    },
  });
};

/**
 * Hook to manually reload the ML model.
 */
export const useReloadModel = () => {
  const userId = localStorage.getItem("userId") || "";

  return useMutation<ReloadModelResponse, Error>({
    mutationFn: () => reloadModel(userId),
  });
};
