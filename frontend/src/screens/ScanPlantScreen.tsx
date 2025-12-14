/**
 * Screen for scanning or uploading plant images.
 * Orchestrates the camera flow and image capture process.
 */
import { useState } from "react";
import { PlantCard } from "@/components/PlantCard";
import { CameraCapture } from "@/components/CameraCapture";
import { useCamera } from "@/hooks/use-camera";
import { useFileUpload } from "@/hooks/use-file-upload";
import { predictPlant } from "@/api/plant";

export const ScanPlantScreen = () => {
  const {
    stream,
    isLoading: isCameraLoading,
    startCamera,
    stopCamera,
  } = useCamera();
  const [capturedImage, setCapturedImage] = useState<string | undefined>();
  const [predictions, setPredictions] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | undefined>();

  const handlePrediction = async (imageDataUrl: string) => {
    console.log('handlePrediction called with:', imageDataUrl.substring(0, 50));
    try {
      setIsLoading(true);
      setError(undefined);
      
      // Convert data URL to File
      const response = await fetch(imageDataUrl);
      const blob = await response.blob();
      const file = new File([blob], 'plant.jpg', { type: 'image/jpeg' });
      
      console.log('Calling predictPlant with file:', file.name, file.size);
      
      // Get predictions
      const result = await predictPlant(file);
      console.log('Predictions received:', result);
      setPredictions(result.predictions || []);
    } catch (err) {
      console.error('Prediction error:', err);
      setError(err instanceof Error ? err.message : "Failed to predict plant");
      setPredictions([]);
    } finally {
      setIsLoading(false);
    }
  };

  const capturedImageHandler = (imageDataUrl: string) => {
    setCapturedImage(imageDataUrl);
    stopCamera();
    handlePrediction(imageDataUrl);
  };

  const { fileInputRef, uploadFile, openFilePicker } = useFileUpload(
    (dataUrl: string) => {
      setCapturedImage(dataUrl);
      handlePrediction(dataUrl);
    }
  );

  return (
    <>
      <div className="flex flex-col items-center min-h-screen w-full p-4 sm:p-8 box-border bg-green-50 overflow-y-auto pb-16">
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
            isLoading={isCameraLoading || isLoading}
            onCameraStart={startCamera}
            onUpload={openFilePicker}
          />
        </div>

        {error && (
          <div className="w-full max-w-4xl mb-4 p-4 bg-red-100 text-red-700 rounded-lg">
            {error}
          </div>
        )}

        {predictions.length > 0 && (
          <div className="w-full max-w-4xl mb-8">
            <h2 className="text-2xl font-bold text-primary mb-4">Prediction:</h2>
            <div className="p-4 bg-white rounded-lg shadow-md">
              <p className="text-lg font-semibold text-gray-800">
                Our model believes this to be {predictions[0].species_name} with {(predictions[0].confidence * 100).toFixed(2)}% certainty.
              </p>
              <p className="text-sm text-gray-600 mt-1">ID: {predictions[0].species_id}</p>
            </div>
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
