/**
 * Sidebar component for navigation.
 * Displays navigation links to main app sections.
 */
import { useNavigate, useLocation } from "@tanstack/react-router";

export const Sidebar = () => {
  const navigate = useNavigate();
  const location = useLocation();

  const isActive = (path: string) => location.pathname === path;

  return (
    <div className="w-64 min-h-screen bg-primary flex flex-col p-4">
      {/* Logo/Title */}
      <div className="mb-8 pt-4">
        <h1 className="text-2xl font-bold text-white text-center">Plantcare</h1>
      </div>

      {/* Navigation */}
      <nav className="flex flex-col gap-2">
        <button
          onClick={() => navigate({ to: "/account" })}
          className={`w-full text-left px-4 py-3 rounded-lg font-medium transition-all duration-200 ${
            isActive("/account")
              ? "bg-white text-primary"
              : "text-white hover:bg-primary-hover"
          }`}
        >
          My Account
        </button>
        <button
          onClick={() => navigate({ to: "/identify" })}
          className={`w-full text-left px-4 py-3 rounded-lg font-medium transition-all duration-200 ${
            isActive("/identify")
              ? "bg-white text-primary"
              : "text-white hover:bg-primary-hover"
          }`}
        >
          Identify Plant
        </button>
      </nav>
    </div>
  );
};

