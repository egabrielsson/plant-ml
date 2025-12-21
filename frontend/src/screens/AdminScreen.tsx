/**
 * Admin-only screen.
 * Only accessible to users with is_admin = true.
 */
import { useEffect } from "react";
import { useNavigate } from "@tanstack/react-router";

export const AdminScreen = () => {
  const navigate = useNavigate();
  const userId = localStorage.getItem("userId");
  const isAdmin = localStorage.getItem("isAdmin") === "true";

  useEffect(() => {
    if (!userId) {
      navigate({ to: "/auth" });
    } else if (!isAdmin) {
      navigate({ to: "/account" });
    }
  }, [userId, isAdmin, navigate]);

  if (!userId || !isAdmin) {
    return null;
  }

  return (
    <div className="flex flex-col items-center min-h-screen w-full p-4 sm:p-8 box-border bg-green-50 overflow-y-auto">
      {/* Header */}
      <div className="w-full flex flex-col items-center mt-4 sm:mt-12 mb-8">
        <h1 className="text-3xl sm:text-5xl font-bold text-primary mb-2 text-center">
          Admin Panel
        </h1>
        <p className="text-base sm:text-lg font-semibold text-gray-800 text-center px-4"></p>
      </div>

      {/* Admin Card */}
      <div className="bg-white rounded-lg shadow-sm p-4 sm:p-6 w-full max-w-lg flex flex-col items-center">
        <h2 className="text-xl sm:text-2xl font-semibold text-gray-800 text-center">
          Admin Access Verified
        </h2>
      </div>
    </div>
  );
};
