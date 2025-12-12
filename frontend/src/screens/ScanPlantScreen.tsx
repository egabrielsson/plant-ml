/**
 * Screen for scanning or uploading plant images.
 * Orchestrates the camera flow and image capture process.
 */
import { useState } from "react";
import { PlantCard } from "@/components/PlantCard";
import { CameraCapture } from "@/components/CameraCapture";
import { useCamera } from "@/hooks/use-camera";
import { useFileUpload } from "@/hooks/use-file-upload";

export const ScanPlantScreen = () => {
  const {
    stream,
    isLoading: isCameraLoading,
    startCamera,
    stopCamera,
  } = useCamera();
  const [capturedImage, setCapturedImage] = useState<string | undefined>();

  const capturedImageHandler = (imageDataUrl: string) => {
    setCapturedImage(imageDataUrl);
    stopCamera();
  };

  const { fileInputRef, uploadFile, openFilePicker } = useFileUpload(
    (dataUrl: string) => {
      setCapturedImage(dataUrl);
    }
  );

  return (
    <>
      <div className="flex flex-col items-center min-h-screen w-full p-4 sm:p-8 box-border bg-green-50 overflow-y-auto">
        <div className="w-full flex flex-col items-center mt-4 sm:mt-12 mb-8">
          <h1 className="text-3xl sm:text-5xl font-bold text-primary mb-2 text-center">
            Identify Plant
          </h1>
          <p className="text-base sm:text-lg font-semibold text-gray-800 text-center px-4">
            Scan or upload images to see what plant it is
          </p>
        </div>
        <div className="flex items-center justify-center w-full max-w-4xl px-2 sm:px-0 mb-8">
          <PlantCard
            imageUrl={capturedImage}
            isLoading={isCameraLoading}
            onCameraStart={startCamera}
            onUpload={openFilePicker}
          />
        </div>
        <input
          type="file"
          ref={fileInputRef}
          className="hidden"
          accept="image/*"
          onChange={uploadFile}
        />
      </div>

      {stream && (
        <CameraCapture
          stream={stream}
          onCapture={capturedImageHandler}
          onCancel={stopCamera}
        />
      )}
    </>
  );
};
