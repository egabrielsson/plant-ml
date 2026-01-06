/**
 * Pipeline loading component that shows processing steps.
 * Gives users visibility into what's happening during prediction.
 */
import { useEffect, useState } from "react";

type Step = {
  label: string;
  duration: number; // estimated ms
};

const PIPELINE_STEPS: Step[] = [
  { label: "Analyzing image", duration: 1500 },
  { label: "Running classification model", duration: 2500 },
  { label: "Generating care instructions", duration: 3000 },
];

type PipelineLoaderProps = {
  isLoading: boolean;
};

export const PipelineLoader = ({ isLoading }: PipelineLoaderProps) => {
  const [currentStep, setCurrentStep] = useState(0);
  const [stepProgress, setStepProgress] = useState(0);

  useEffect(() => {
    if (!isLoading) {
      setCurrentStep(0);
      setStepProgress(0);
      return;
    }

    let stepIndex = 0;
    let progress = 0;
    const intervalMs = 50;

    const interval = setInterval(() => {
      if (stepIndex >= PIPELINE_STEPS.length) {
        // Stay on last step with pulsing progress
        progress = (progress + 2) % 100;
        setStepProgress(progress);
        return;
      }

      const step = PIPELINE_STEPS[stepIndex];
      const incrementPerTick = (100 / step.duration) * intervalMs;
      progress += incrementPerTick;

      if (progress >= 100) {
        progress = 0;
        stepIndex += 1;
        setCurrentStep(stepIndex);
      }

      setStepProgress(Math.min(progress, 100));
    }, intervalMs);

    return () => clearInterval(interval);
  }, [isLoading]);

  if (!isLoading) return null;

  return (
    <div className="w-full max-w-md mx-auto py-6">
      <div className="space-y-3">
        {PIPELINE_STEPS.map((step, index) => {
          const isComplete = index < currentStep;
          const isActive = index === currentStep;
          const isPending = index > currentStep;

          return (
            <div key={step.label} className="flex items-center gap-3">
              {/* Step indicator */}
              <div className="flex-shrink-0 w-6 h-6 flex items-center justify-center">
                {isComplete ? (
                  <div className="w-5 h-5 rounded-full bg-primary flex items-center justify-center">
                    <svg
                      className="w-3 h-3 text-white"
                      fill="none"
                      viewBox="0 0 24 24"
                      stroke="currentColor"
                      strokeWidth={3}
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        d="M5 13l4 4L19 7"
                      />
                    </svg>
                  </div>
                ) : isActive ? (
                  <div className="w-5 h-5 rounded-full border-2 border-primary border-t-transparent animate-spin" />
                ) : (
                  <div className="w-5 h-5 rounded-full border-2 border-gray-300" />
                )}
              </div>

              {/* Step content */}
              <div className="flex-1 min-w-0">
                <p
                  className={`text-sm font-medium ${
                    isComplete
                      ? "text-primary"
                      : isActive
                      ? "text-gray-800"
                      : "text-gray-400"
                  }`}
                >
                  {step.label}
                </p>

                {/* Progress bar for active step */}
                {isActive && (
                  <div className="mt-1.5 h-1 bg-gray-200 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-primary transition-all duration-100 ease-linear rounded-full"
                      style={{ width: `${stepProgress}%` }}
                    />
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Connector lines */}
      <style>{`
        @keyframes pulse-subtle {
          0%, 100% { opacity: 0.6; }
          50% { opacity: 1; }
        }
      `}</style>
    </div>
  );
};
