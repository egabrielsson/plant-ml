import { useMutation, useQueryClient } from "@tanstack/react-query";
import { predictPlant } from "@/api/plant";
import type { PlantPrediction } from "@/types";

export type PredictPlantResponse = {
  predictions: PlantPrediction[];
  quality_warnings?: string[];
  care_instructions?: string;
};

/**
 * Converts a data URL string to a File object.
 */
const dataUrlToFile = async (dataUrl: string): Promise<File> => {
  const response = await fetch(dataUrl);
  const blob = await response.blob();
  return new File([blob], "plant.jpg", { type: "image/jpeg" });
};

/**
 * Wraps the POST request mutation for predicting plant species using TanStack Query.
 */
export const usePredictPlant = () => {
  const queryClient = useQueryClient();

  return useMutation<PredictPlantResponse, Error, string>({
    mutationKey: ["predict-plant"],
    mutationFn: async (dataUrl: string) => {
      const userId = localStorage.getItem("userId");
      if (!userId) {
        throw new Error("User ID not found. Please log in first.");
      }
      const file = await dataUrlToFile(dataUrl);
      return predictPlant(file, userId);
    },
    onSuccess: () => {
      const userId = localStorage.getItem("userId");
      if (userId) {
        queryClient.invalidateQueries({ queryKey: ["my-predictions", userId] });
      }
    },
  });
};
