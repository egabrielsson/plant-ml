/**
 * Card component for displaying a single prediction group.
 * Shows the top prediction prominently and lists remaining predictions below.
 */
import type { PredictionGroup } from "@/types";

type PredictionCardProps = {
  group: PredictionGroup;
};

export const PredictionCard = ({ group }: PredictionCardProps) => {
  const topPrediction = group.predictions.find((p) => p.rank === 1);
  const remainingPredictions = group.predictions
    .filter((p) => p.rank > 1)
    .sort((a, b) => a.rank - b.rank);

  const date = new Date(group.created_at);
  const formattedDate = date.toLocaleDateString("en-US", {
    year: "numeric",
    month: "long",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });

  return (
    <div className="w-full bg-white rounded-lg shadow-md p-6 mb-4">
      <div className="mb-4 pb-4 border-b border-gray-200">
        <p className="text-sm text-gray-500">{formattedDate}</p>
      </div>

      {topPrediction && (
        <div className="mb-4">
          <div className="bg-primary/10 rounded-lg p-4 mb-2">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm font-semibold text-primary">
                Top Prediction
              </span>
              <span className="text-xs text-gray-500">
                Rank {topPrediction.rank}
              </span>
            </div>
            <h3 className="text-xl font-bold text-gray-800 mb-1">
              {topPrediction.species_name}
            </h3>
            <p className="text-sm text-gray-600">
              Species ID: {topPrediction.species_id}
            </p>
            <p className="text-sm text-gray-500 mt-1">
              Confidence: {(topPrediction.confidence * 100).toFixed(2)}%
            </p>
          </div>
        </div>
      )}

      {remainingPredictions.length > 0 && (
        <div>
          <h4 className="text-sm font-semibold text-gray-700 mb-3">
            Other Predictions:
          </h4>
          <div className="space-y-2">
            {remainingPredictions.map((pred) => (
              <div
                key={pred.rank}
                className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
              >
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-xs font-medium text-gray-500">
                      Rank {pred.rank}
                    </span>
                    <span className="text-sm font-semibold text-gray-800">
                      {pred.species_name}
                    </span>
                  </div>
                  <p className="text-xs text-gray-600">
                    Species ID: {pred.species_id}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-xs text-gray-500">
                    {(pred.confidence * 100).toFixed(1)}%
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
