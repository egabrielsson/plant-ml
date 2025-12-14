/**
 * Component that displays image quality warnings and provides an option to retake the photo.
 */
const ISSUE_MESSAGES: Record<string, string> = {
  too_blurry: "Image appears blurry",
  too_dark: "Image is too dark",
  too_bright: "Image is too bright",
  low_resolution: "Image resolution is low",
};

type QualityWarningCardProps = {
  warnings: string[];
  onRetake: () => void;
};

export const QualityWarningCard = ({
  warnings,
  onRetake,
}: QualityWarningCardProps) => {
  if (warnings.length === 0) return null;

  return (
    <div className="w-full max-w-4xl mb-8">
      <div className="p-6 bg-yellow-50 border-2 border-yellow-400 rounded-lg">
        <h2 className="text-2xl font-bold text-yellow-800 mb-3">
          Image Quality Issue Detected
        </h2>
        <p className="text-base text-yellow-700 mb-4">
          Please take a new photo. The current image has the following issues:
        </p>
        <ul className="list-disc list-inside mb-4 text-yellow-700 space-y-1">
          {warnings.map((warning, index) => (
            <li key={index}>{ISSUE_MESSAGES[warning] || warning}</li>
          ))}
        </ul>
        <button
          onClick={onRetake}
          className="px-6 py-3 rounded-lg text-base font-medium cursor-pointer border-none transition-all duration-200 bg-primary text-white hover:bg-primary-hover"
        >
          Take New Photo
        </button>
      </div>
    </div>
  );
};
