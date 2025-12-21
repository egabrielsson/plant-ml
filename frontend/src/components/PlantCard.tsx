/**
 * Card component that displays the plant image and action buttons to capture or upload an image.
 */
import { Loader } from "./Loader";
import PlantPlaceholder from "@/assets/plant-placeholder.svg";

type PlantCardProps = {
  imageUrl?: string;
  isLoading?: boolean;
  onCameraStart: () => void;
  onUpload: () => void;
  onSubmit?: () => void;
  showActionButtons?: boolean;
};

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
  onSubmit,
  showActionButtons = false,
}: PlantCardProps) => {
  const hasImage = !!imageUrl;
  return (
    <div className="bg-white rounded-lg shadow-sm p-4 sm:p-6 w-full max-w-lg lg:max-w-2xl flex flex-col items-center">
      <div className="w-full aspect-4/3 rounded-[10px] mb-4 sm:mb-6 overflow-hidden flex items-center justify-center bg-gray-100 relative">
        {isLoading ? (
          <Loader />
        ) : imageUrl ? (
          <img
            src={imageUrl}
            alt="Plant"
            className="w-full h-full object-cover"
          />
        ) : (
          <img
            src={PlantPlaceholder}
            alt="Upload a plant"
            className="w-full h-full object-cover rounded-[10px]"
          />
        )}
      </div>

      <div className="flex flex-row gap-3 sm:gap-4 w-full justify-center">
        {showActionButtons && hasImage && onSubmit ? (
          <button
            onClick={onSubmit}
            disabled={isLoading}
            className="flex-1 sm:flex-none px-6 sm:px-8 py-3 rounded-lg text-sm sm:text-base font-medium cursor-pointer border-none transition-all duration-200 bg-primary text-white hover:bg-primary-hover disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isLoading ? "Identifying..." : "Identify Plant"}
          </button>
        ) : null}
        <button
          className={`flex-1 sm:flex-none px-6 sm:px-8 py-3 rounded-lg text-sm sm:text-base font-medium cursor-pointer border-none transition-all duration-200 font-inherit ${
            hasImage
              ? "bg-[#f0f0f0] text-[#363533] hover:bg-[#e8e7e5]"
              : "bg-primary text-white hover:bg-primary-hover"
          }`}
          onClick={onCameraStart}
          disabled={isLoading}
        >
          Take photo
        </button>
        <button
          className="flex-1 sm:flex-none px-6 sm:px-8 py-3 rounded-lg text-sm sm:text-base font-medium cursor-pointer border-none transition-all duration-200 font-inherit bg-[#f0f0f0] text-[#363533] hover:bg-[#e8e7e5]"
          onClick={onUpload}
          disabled={isLoading}
        >
          Upload image
        </button>
      </div>
    </div>
  );
};
