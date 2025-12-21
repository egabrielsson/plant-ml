import { useQuery } from "@tanstack/react-query";
import { getMyPredictions } from "@/api/plant";
import type { MyPredictionsResponse } from "@/types";

/**
 * Hook to fetch all predictions for the current user.
 */
export const useMyPredictions = () => {
  const userId = localStorage.getItem("userId");

  return useQuery<MyPredictionsResponse, Error>({
    queryKey: ["my-predictions", userId],
    queryFn: async () => {
      if (!userId) {
        throw new Error("User ID not found. Please log in first.");
      }
      return getMyPredictions(userId);
    },
    enabled: !!userId,
  });
};
