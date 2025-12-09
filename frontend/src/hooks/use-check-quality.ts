import { useMutation } from "@tanstack/react-query";
import { checkImageQuality } from "@/api/plant";
import { type CheckQualityRequest, type CheckQualityResponse } from "@/types";

/**
 * Wraps the POST request mutation for checking image quality using TanStack Query.
 */
export const useCheckQuality = () => {
  return useMutation<CheckQualityResponse, Error, CheckQualityRequest>({
    mutationKey: ["check-quality"],
    mutationFn: checkImageQuality,
  });
};

