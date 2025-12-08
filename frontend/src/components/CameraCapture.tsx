/**
 * Component that displays a live camera feed and allows the user to capture a photo.
 */
import { useRef, useEffect } from "react";

type CameraCaptureProps = {
  stream: MediaStream;
  onCapture: (imageDataUrl: string) => void;
  onCancel: () => void;
};

export const CameraCapture = ({
  stream,
  onCapture,
  onCancel,
}: CameraCaptureProps) => {
  const videoRef = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    if (stream && videoRef.current) {
      videoRef.current.srcObject = stream;
    }
  }, [stream]);

  const handleCapture = () => {
    if (videoRef.current) {
      const canvas = document.createElement("canvas");
      canvas.width = videoRef.current.videoWidth;
      canvas.height = videoRef.current.videoHeight;
      const ctx = canvas.getContext("2d");

      if (ctx) {
        ctx.drawImage(videoRef.current, 0, 0);
        const dataUrl = canvas.toDataURL("image/jpeg");
        onCapture(dataUrl);
      }
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-90 flex flex-col items-center justify-center z-50 p-4">
      <div className="relative w-full max-w-5xl h-[60vh] sm:h-[80vh] bg-black rounded-lg overflow-hidden flex items-center justify-center">
        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          className="w-full h-full object-contain"
          onLoadedMetadata={() => videoRef.current?.play()}
        />
      </div>
      <div className="flex gap-4 mt-4 sm:mt-6 w-full justify-center">
        <button
          onClick={handleCapture}
          className="flex-1 sm:flex-none px-6 sm:px-8 py-3 rounded-lg text-sm sm:text-base font-medium bg-primary text-white hover:bg-primary-hover max-w-[200px]"
        >
          Capture
        </button>
        <button
          onClick={onCancel}
          className="flex-1 sm:flex-none px-6 sm:px-8 py-3 rounded-lg text-sm sm:text-base font-medium bg-gray-600 text-white hover:bg-gray-700 max-w-[200px]"
        >
          Cancel
        </button>
      </div>
    </div>
  );
};
