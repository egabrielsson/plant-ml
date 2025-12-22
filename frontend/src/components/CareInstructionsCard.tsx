/**
 * Card component for displaying plant care instructions.
 * Parses the LLM response and displays it in a structured, readable format.
 */

type CareInstructionsCardProps = {
  instructions: string;
};

type ParsedCare = {
  commonName: string;
  watering: string;
  light: string;
  temperature: string;
  difficulty: string;
  petSafety: string;
  proTip: string;
};

const parseCareInstructions = (raw: string): ParsedCare => {
  const lines = raw.split("\n").filter((line) => line.trim());
  const parsed: ParsedCare = {
    commonName: "",
    watering: "",
    light: "",
    temperature: "",
    difficulty: "",
    petSafety: "",
    proTip: "",
  };

  for (const line of lines) {
    const lower = line.toLowerCase();
    if (lower.startsWith("common name:")) {
      parsed.commonName = line.substring(12).trim();
    } else if (lower.startsWith("watering:")) {
      parsed.watering = line.substring(9).trim();
    } else if (lower.startsWith("light:")) {
      parsed.light = line.substring(6).trim();
    } else if (lower.startsWith("temperature:")) {
      parsed.temperature = line.substring(12).trim();
    } else if (lower.startsWith("difficulty:")) {
      parsed.difficulty = line.substring(11).trim();
    } else if (lower.startsWith("pet safety:")) {
      parsed.petSafety = line.substring(11).trim();
    } else if (lower.startsWith("pro tip:")) {
      parsed.proTip = line.substring(8).trim();
    }
  }

  return parsed;
};

const getDifficultyStyle = (
  difficulty: string
): { dot: string; text: string } => {
  const lower = difficulty.toLowerCase();
  if (lower.startsWith("easy"))
    return { dot: "bg-emerald-500", text: "text-gray-700" };
  if (lower.startsWith("moderate"))
    return { dot: "bg-amber-500", text: "text-gray-700" };
  if (lower.startsWith("difficult") || lower.startsWith("hard"))
    return { dot: "bg-red-500", text: "text-gray-700" };
  return { dot: "bg-gray-400", text: "text-gray-700" };
};

const getPetSafetyStyle = (safety: string): { dot: string; text: string } => {
  const lower = safety.toLowerCase();
  if (lower.includes("toxic") || lower.includes("poisonous"))
    return { dot: "bg-red-500", text: "text-gray-700" };
  if (lower.includes("safe"))
    return { dot: "bg-emerald-500", text: "text-gray-700" };
  return { dot: "bg-gray-400", text: "text-gray-700" };
};

const CareItem = ({ label, value }: { label: string; value: string }) => {
  if (!value) return null;

  return (
    <div className="py-3 border-b border-gray-100 last:border-b-0">
      <dt className="text-xs font-semibold uppercase tracking-wide text-primary mb-1">
        {label}
      </dt>
      <dd className="text-sm text-gray-700 leading-relaxed">{value}</dd>
    </div>
  );
};

export const CareInstructionsCard = ({
  instructions,
}: CareInstructionsCardProps) => {
  const care = parseCareInstructions(instructions);

  return (
    <div className="mt-4 bg-white rounded-lg shadow-md overflow-hidden">
      {/* Header */}
      <div className="bg-primary/5 px-4 py-3 border-b border-primary/10">
        <h3 className="text-lg font-bold text-primary">Care Guide</h3>
        {care.commonName && (
          <p className="text-sm text-gray-600 mt-0.5">
            Common name: {care.commonName}
          </p>
        )}
      </div>

      {/* Quick info */}
      <div className="px-4 py-3 flex flex-wrap gap-4 border-b border-gray-100">
        {care.difficulty && (
          <div className="flex items-center gap-2">
            <span
              className={`w-2 h-2 rounded-full ${
                getDifficultyStyle(care.difficulty).dot
              }`}
            />
            <span
              className={`text-sm font-medium ${
                getDifficultyStyle(care.difficulty).text
              }`}
            >
              {care.difficulty.split(" - ")[0].split("-")[0].trim()}
            </span>
          </div>
        )}
        {care.petSafety && (
          <div className="flex items-center gap-2">
            <span
              className={`w-2 h-2 rounded-full ${
                getPetSafetyStyle(care.petSafety).dot
              }`}
            />
            <span
              className={`text-sm font-medium ${
                getPetSafetyStyle(care.petSafety).text
              }`}
            >
              {care.petSafety.toLowerCase().includes("toxic")
                ? "Toxic to pets"
                : "Pet safe"}
            </span>
          </div>
        )}
      </div>

      {/* Care details */}
      <dl className="px-4">
        <CareItem label="Watering" value={care.watering} />
        <CareItem label="Light" value={care.light} />
        <CareItem label="Temperature" value={care.temperature} />
        {care.difficulty && care.difficulty.includes("-") && (
          <CareItem
            label="Difficulty"
            value={care.difficulty.split("-").slice(1).join("-").trim()}
          />
        )}
        {care.petSafety && (
          <CareItem label="Pet Safety" value={care.petSafety} />
        )}
      </dl>

      {/* Pro tip footer */}
      {care.proTip && (
        <div className="bg-primary/5 px-4 py-3 mt-2">
          <p className="text-xs font-semibold uppercase tracking-wide text-primary mb-1">
            Pro Tip
          </p>
          <p className="text-sm text-gray-700 leading-relaxed italic">
            {care.proTip}
          </p>
        </div>
      )}
    </div>
  );
};
