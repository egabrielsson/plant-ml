import { useMutation } from "@tanstack/react-query";
import { processImage } from "@/api/plant";
import { type ProcessImageRequest, type ProcessImageResponse } from "@/types";

/**
 * Wraps the POST request mutation for sending image data and handling the response using Tanstack Query.
 */
export const useProcessImage = () => {
  return useMutation<ProcessImageResponse, Error, ProcessImageRequest>({
    mutationKey: ["process-image"],
    mutationFn: processImage,
  });
};
