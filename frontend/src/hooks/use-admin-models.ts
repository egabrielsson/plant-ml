import { useQuery } from "@tanstack/react-query";
import { getAdminModels } from "@/api/admin";
import type { ModelVersion } from "@/types";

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
