import { PlantCard } from "@/components/PlantCard";

export const ScanPlant = () => {
  const takePhoto = () => {};

  const uploadImage = () => {};

  return (
    <div className="flex flex-col items-center justify-center min-h-screen w-screen p-8 box-border overflow-hidden bg-[#f9f8f6]">
      <div className="absolute top-8 w-full flex flex-col items-center">
        <h1 className="text-5xl font-bold text-primary mb-2 text-center">
          Plantcare
        </h1>
        <p className="text-lg font-semibold text-gray-800 text-center">
          Scan or upload images to see what plant it is
        </p>
      </div>
      <div className="flex items-center justify-center w-full">
        <PlantCard onTakePhoto={takePhoto} onUploadImage={uploadImage} />
      </div>
    </div>
  );
};
