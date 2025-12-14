import { useMutation } from "@tanstack/react-query";
import { predictPlant } from "@/api/plant";
import type { PlantPrediction } from "@/types";

export type PredictPlantResponse = {
  predictions: PlantPrediction[];
  quality_warnings?: string[];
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
  return useMutation<PredictPlantResponse, Error, string>({
    mutationKey: ["predict-plant"],
    mutationFn: async (dataUrl: string) => {
      const file = await dataUrlToFile(dataUrl);
      return predictPlant(file);
    },
  });
};
