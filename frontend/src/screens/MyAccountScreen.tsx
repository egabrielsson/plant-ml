/**
 * Screen for displaying user account information.
 * Shows user ID and provides sign out functionality.
 */
import { useEffect, useState } from "react";
import { useNavigate } from "@tanstack/react-router";

export const MyAccountScreen = () => {
  const navigate = useNavigate();
  const [userId, setUserId] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    const storedId = localStorage.getItem("userId");
    if (!storedId) {
      navigate({ to: "/" });
      return;
    }
    setUserId(storedId);
  }, [navigate]);

  const handleCopyId = async () => {
    if (userId) {
      await navigator.clipboard.writeText(userId);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const handleSignOut = () => {
    localStorage.removeItem("userId");
    navigate({ to: "/" });
  };

  if (!userId) {
    return null;
  }

  return (
    <div className="flex flex-col items-center min-h-screen w-full p-4 sm:p-8 box-border bg-green-50 overflow-y-auto">
      {/* Header */}
      <div className="w-full flex flex-col items-center mt-4 sm:mt-12 mb-8">
        <h1 className="text-3xl sm:text-5xl font-bold text-primary mb-2 text-center">
          Plantcare
        </h1>
      </div>

      {/* Account Card */}
      <div className="bg-white rounded-lg shadow-sm p-4 sm:p-6 w-full max-w-lg flex flex-col items-center">
        <h2 className="text-xl sm:text-2xl font-semibold text-gray-800 text-center mb-6">
          My Account
        </h2>

        {/* User ID Section */}
        <div className="flex flex-col items-center w-full mb-6">
          <label className="text-sm font-medium text-gray-600 mb-3 text-center">
            User ID
          </label>
          <div className="flex items-center gap-3">
            <div className="px-6 py-4 bg-gray-100 rounded-lg text-center">
              <span className="text-lg font-mono tracking-wider text-gray-800">
                {userId}
              </span>
            </div>
            <button
              onClick={handleCopyId}
              className="p-3 hover:bg-gray-100 rounded-lg transition-colors"
              title="Copy to clipboard"
            >
              {copied ? (
                <svg
                  className="w-5 h-5 text-primary"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M5 13l4 4L19 7"
                  />
                </svg>
              ) : (
                <svg
                  className="w-5 h-5 text-gray-500"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"
                  />
                </svg>
              )}
            </button>
          </div>
        </div>

        {/* Sign Out Button */}
        <button
          onClick={handleSignOut}
          className="w-full sm:w-auto px-6 sm:px-8 py-3 rounded-lg text-sm sm:text-base font-medium cursor-pointer border-none transition-all duration-200 bg-[#f0f0f0] text-[#363533] hover:bg-[#e8e7e5]"
        >
          Sign Out
        </button>
      </div>
    </div>
  );
};

