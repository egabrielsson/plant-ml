/**
 * Screen for displaying all user predictions.
 * Shows predictions grouped by prediction_id in cards.
 */
import { useNavigate } from "@tanstack/react-router";
import { useEffect } from "react";
import { useMyPredictions } from "@/hooks/use-my-predictions";
import { PredictionCard } from "@/components/PredictionCard";

export const MyPredictionsScreen = () => {
  const navigate = useNavigate();
  const { data, isLoading, error } = useMyPredictions();

  useEffect(() => {
    const userId = localStorage.getItem("userId");
    if (!userId) {
      navigate({ to: "/auth" });
    }
  }, [navigate]);

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen w-full p-4 bg-green-50">
        <div className="text-lg text-gray-600">Loading predictions...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen w-full p-4 bg-green-50">
        <div className="text-lg text-red-600 mb-4">
          {error.message || "Failed to load predictions"}
        </div>
      </div>
    );
  }

  const predictions = data?.predictions || [];
  const totalPredictions = predictions.length;

  return (
    <div className="flex flex-col items-center min-h-screen w-full p-4 sm:p-8 box-border bg-green-50 overflow-y-auto pb-16">
      <div className="w-full max-w-4xl">
        <div className="mb-6">
          <h1 className="text-3xl sm:text-5xl font-bold text-primary mb-2">
            My Predictions
          </h1>
          <p className="text-base sm:text-lg font-semibold text-gray-800 mb-2">
            View all your plant identification predictions
          </p>
          {totalPredictions > 0 && (
            <p className="text-sm text-gray-600">
              {totalPredictions} prediction{totalPredictions !== 1 ? "s" : ""}{" "}
              made
            </p>
          )}
        </div>

        {predictions.length === 0 ? (
          <div className="bg-white rounded-lg shadow-md p-8 text-center">
            <p className="text-lg text-gray-600">
              No predictions yet. Start identifying plants to see your results
              here!
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            {predictions.map((group) => (
              <PredictionCard key={group.prediction_id} group={group} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
