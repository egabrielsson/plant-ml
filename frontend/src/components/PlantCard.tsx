/**
 * Card component that displays the plant image and action buttons to capture or upload an image.
 */
import { useEffect } from "react";
import { Loader } from "./Loader";
import { useProcessImage } from "@/hooks/use-process-image";
import { useCheckQuality } from "@/hooks/use-check-quality";

type PlantCardProps = {
  imageUrl?: string;
  isLoading?: boolean;
  onCameraStart: () => void;
  onUpload: () => void;
};

const DEFAULT_IMAGE =
  "https://images.unsplash.com/photo-1466692476868-aef1dfb1e735?w=600&h=450&fit=crop";

const ISSUE_MESSAGES: Record<string, string> = {
  too_blurry: "Image appears blurry",
  too_dark: "Image is too dark",
  too_bright: "Image is too bright",
  low_resolution: "Image resolution is low",
};

export const PlantCard = ({
  imageUrl,
  isLoading = false,
  onCameraStart,
  onUpload,
}: PlantCardProps) => {
  const {
    mutate: processImage,
    isPending,
    isSuccess,
    isError,
  } = useProcessImage();

  const {
    mutate: checkQuality,
    data: qualityData,
    isPending: isCheckingQuality,
  } = useCheckQuality();

  const hasImage = !!imageUrl;

  // Check quality when image changes
  useEffect(() => {
    if (imageUrl) {
      checkQuality({ image: imageUrl });
    }
  }, [imageUrl, checkQuality]);

  const analyzeImage = () => {
    if (!imageUrl) return;
    processImage({ image: imageUrl });
  };

  const hasQualityIssues = qualityData && !qualityData.is_acceptable;

  return (
    <div className="bg-white rounded-lg shadow-sm p-4 sm:p-6 w-full max-w-lg lg:max-w-2xl flex flex-col items-center">
      <div className="w-full aspect-4/3 rounded-[10px] mb-4 sm:mb-6 overflow-hidden flex items-center justify-center bg-gray-100 relative">
        {isLoading || isPending ? (
          <Loader />
        ) : (
          <img
            src={imageUrl || DEFAULT_IMAGE}
            alt="Plant"
            className="w-full h-full object-cover"
          />
        )}

        {isSuccess && (
          <div className="absolute bottom-4 left-0 right-0 text-center bg-green-500 text-white py-2 mx-4 rounded bg-opacity-90 text-sm sm:text-base">
            Success!
          </div>
        )}

        {isError && (
          <div className="absolute bottom-4 left-0 right-0 text-center bg-red-500 text-white py-2 mx-4 rounded bg-opacity-90 text-sm sm:text-base">
            Something went wrong
          </div>
        )}
      </div>

      {/* Quality warning */}
      {hasImage && isCheckingQuality && (
        <p className="text-gray-500 text-sm mb-4">Checking image quality...</p>
      )}
      {hasImage && hasQualityIssues && (
        <p className="text-amber-600 text-sm mb-4">
          ⚠ {qualityData.issues.map((i) => ISSUE_MESSAGES[i] || i).join(", ")}
        </p>
      )}

      <div
        className={`flex flex-col sm:flex-row gap-3 sm:gap-4 w-full ${
          hasImage ? "sm:justify-between" : "sm:justify-center"
        }`}
      >
        <div className="flex flex-col sm:flex-row gap-3 sm:gap-4 w-full sm:w-auto">
          <button
            className={`w-full sm:w-auto px-6 sm:px-8 py-3 rounded-lg text-sm sm:text-base font-medium cursor-pointer border-none transition-all duration-200 font-inherit ${
              hasImage
                ? "bg-[#f0f0f0] text-[#363533] hover:bg-[#e8e7e5]"
                : "bg-primary text-white hover:bg-primary-hover"
            }`}
            onClick={onCameraStart}
            disabled={isPending}
          >
            Take photo
          </button>
          <button
            className="w-full sm:w-auto px-6 sm:px-8 py-3 rounded-lg text-sm sm:text-base font-medium cursor-pointer border-none transition-all duration-200 font-inherit bg-[#f0f0f0] text-[#363533] hover:bg-[#e8e7e5]"
            onClick={onUpload}
            disabled={isPending}
          >
            Upload image
          </button>
        </div>

        {hasImage && (
          <button
            className="w-full sm:w-auto px-6 sm:px-8 py-3 rounded-lg text-sm sm:text-base font-medium cursor-pointer border-none transition-all duration-200 font-inherit bg-primary text-white hover:bg-primary-hover disabled:bg-gray-400"
            onClick={analyzeImage}
            disabled={isPending}
          >
            {isPending ? "Processing..." : "Proceed"}
          </button>
        )}
      </div>
    </div>
  );
};
