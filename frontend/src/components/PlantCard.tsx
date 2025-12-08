/**
 * Card component that displays the plant image and action buttons to capture or upload an image.
 */
import { Loader } from "./Loader";

type PlantCardProps = {
  imageSrc?: string;
  isLoading?: boolean;
  onCameraStart: () => void;
  onUpload: () => void;
  onProceed?: () => void;
};

const DEFAULT_IMAGE =
  "https://images.unsplash.com/photo-1466692476868-aef1dfb1e735?w=600&h=450&fit=crop";

export const PlantCard = ({
  imageSrc,
  isLoading = false,
  onCameraStart,
  onUpload,
  onProceed,
}: PlantCardProps) => {
  const hasImage = !!imageSrc;

  return (
    <div className="bg-white rounded-lg shadow-sm p-6 max-w-2xl w-full flex flex-col items-center">
      <div className="w-[500px] h-[375px] rounded-[10px] mb-6 overflow-hidden flex items-center justify-center bg-gray-100">
        {isLoading ? (
          <Loader />
        ) : (
          <img
            src={imageSrc || DEFAULT_IMAGE}
            alt="Plant"
            className="w-full h-full object-cover"
          />
        )}
      </div>
      <div className="flex gap-4 w-full justify-center">
        {hasImage ? (
          <>
            <button
              className="px-8 py-3 rounded-lg text-base font-medium cursor-pointer border-none transition-all duration-200 font-inherit bg-[#f0f0f0] text-[#363533] hover:bg-[#e8e7e5]"
              onClick={onCameraStart}
            >
              Re-take image
            </button>
            <button
              className="px-8 py-3 rounded-lg text-base font-medium cursor-pointer border-none transition-all duration-200 font-inherit bg-primary text-white hover:bg-primary-hover"
              onClick={onProceed}
            >
              Proceed
            </button>
          </>
        ) : (
          <>
            <button
              className="px-8 py-3 rounded-lg text-base font-medium cursor-pointer border-none transition-all duration-200 font-inherit bg-primary text-white hover:bg-primary-hover"
              onClick={onCameraStart}
            >
              Take photo
            </button>
            <button
              className="px-8 py-3 rounded-lg text-base font-medium cursor-pointer border-none transition-all duration-200 font-inherit bg-[#f0f0f0] text-[#363533] hover:bg-[#e8e7e5]"
              onClick={onUpload}
            >
              Upload image
            </button>
          </>
        )}
      </div>
    </div>
  );
};
