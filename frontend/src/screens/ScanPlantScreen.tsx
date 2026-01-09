/**
 * Screen for scanning or uploading plant images.
 * Orchestrates the camera flow and image capture process.
 */
import { useState } from "react";
import { PlantCard } from "@/components/PlantCard";
import { CameraCapture } from "@/components/CameraCapture";
import { CareInstructionsCard } from "@/components/CareInstructionsCard";
import { PipelineLoader } from "@/components/PipelineLoader";
import { useCamera } from "@/hooks/use-camera";
import { useFileUpload } from "@/hooks/use-file-upload";
import { usePredictPlant } from "@/hooks/use-predict-plant";

export const ScanPlantScreen = () => {
  const {
    stream,
    isLoading: isCameraLoading,
    startCamera,
    stopCamera,
  } = useCamera();
  const [capturedImage, setCapturedImage] = useState<string | undefined>();

  const {
    mutate: predictPlant,
    isPending: isLoading,
    error: mutationError,
    data: predictionData,
    reset: resetPrediction,
  } = usePredictPlant();

  const predictions = predictionData?.predictions || [];
  const careInstructions = predictionData?.care_instructions;
  const qualityWarnings = predictionData?.quality_warnings || [];

  const handleSubmit = () => {
    if (!capturedImage) return;

    console.log("handleSubmit called with:", capturedImage.substring(0, 50));
    predictPlant(capturedImage);
  };

  const capturedImageHandler = (imageDataUrl: string) => {
    setCapturedImage(imageDataUrl);
    resetPrediction();
    stopCamera();
  };

  const { fileInputRef, uploadFile, openFilePicker } = useFileUpload(
    (dataUrl: string) => {
      setCapturedImage(dataUrl);
      resetPrediction();
    }
  );

  return (
    <>
      <div className="flex flex-col items-center min-h-screen w-full p-4 sm:p-4 box-border bg-green-50 overflow-y-auto pb-16">
        <div className="w-full flex flex-col items-center mt-2 sm:mt-4 mb-4">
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
            isLoading={isCameraLoading || isLoading}
            onCameraStart={startCamera}
            onUpload={openFilePicker}
            onSubmit={handleSubmit}
            showActionButtons={!!capturedImage}
          />
        </div>

        {/* Pipeline loader - shows during prediction */}
        {isLoading && (
          <div className="w-full max-w-4xl mb-4">
            <PipelineLoader isLoading={isLoading} />
          </div>
        )}

        {mutationError && (
          <div className="w-full max-w-4xl mb-4 p-4 bg-red-100 text-red-700 rounded-lg">
            {mutationError.message || "Failed to predict plant"}
          </div>
        )}

        {/* Quality warnings - shown as informational, prediction still proceeds */}
        {qualityWarnings.length > 0 && predictions.length > 0 && (
          <div className="w-full max-w-4xl mb-4">
            <div className="p-4 bg-amber-50 border border-amber-300 rounded-lg">
              <p className="text-amber-800 font-medium mb-2">
                ⚠️ Image quality note
              </p>
              <p className="text-amber-700 text-sm">
                The image quality may affect prediction accuracy. For best
                results, use a clear, well-lit photo.
              </p>
            </div>
          </div>
        )}

        {predictions.length > 0 && (
          <div className="w-full max-w-4xl mb-8">
            <h2 className="text-2xl font-bold text-primary mb-4">
              Prediction:
            </h2>
            <div className="p-4 bg-white rounded-lg shadow-md">
              <p className="text-lg font-semibold text-gray-800">
                Our model believes this to be {predictions[0].species_name} with{" "}
                {(predictions[0].confidence * 100).toFixed(2)}% certainty.
              </p>
              <p className="text-sm text-gray-600 mt-1">
                ID: {predictions[0].species_id}
              </p>
            </div>

            {careInstructions && (
              <CareInstructionsCard instructions={careInstructions} />
            )}
          </div>
        )}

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
