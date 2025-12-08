type PlantCardProps = {
  onTakePhoto?: () => void;
  onUploadImage?: () => void;
};

export const PlantCard = ({ onTakePhoto, onUploadImage }: PlantCardProps) => {
  return (
    <div className="bg-white rounded-lg shadow-sm p-6 max-w-2xl w-full flex flex-col items-center">
      <img
        src="https://images.unsplash.com/photo-1466692476868-aef1dfb1e735?w=600&h=450&fit=crop"
        alt="Plant"
        className="w-[500px] h-[375px] rounded-[10px] mb-6 object-cover"
      />
      <div className="flex gap-4 w-full justify-center">
        <button
          className="px-8 py-3 rounded-lg text-base font-medium cursor-pointer border-none transition-all duration-200 font-inherit bg-primary text-white hover:bg-primary-hover"
          onClick={onTakePhoto}
        >
          Take photo
        </button>
        <button
          className="px-8 py-3 rounded-lg text-base font-medium cursor-pointer border-none transition-all duration-200 font-inherit bg-[#f0f0f0] text-[#363533] hover:bg-[#e8e7e5]"
          onClick={onUploadImage}
        >
          Upload image
        </button>
      </div>
    </div>
  );
};
