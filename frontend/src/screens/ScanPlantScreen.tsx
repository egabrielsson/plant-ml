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
  const { stream, isLoading, startCamera, stopCamera } = useCamera();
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

  const handleProceed = () => {
    console.log("Proceeding with image...");
  };

  return (
    <>
      <div className="flex flex-col items-center justify-center min-h-screen w-screen p-8 box-border overflow-hidden bg-green-50">
        <div className="absolute top-8 w-full flex flex-col items-center">
          <h1 className="text-5xl font-bold text-primary mb-2 text-center">
            Plantcare
          </h1>
          <p className="text-lg font-semibold text-gray-800 text-center">
            Scan or upload images to see what plant it is
          </p>
        </div>
        <div className="flex items-center justify-center w-full">
          <PlantCard
            imageSrc={capturedImage}
            isLoading={isLoading}
            onCameraStart={startCamera}
            onUpload={openFilePicker}
            onProceed={handleProceed}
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
