/**
 * Sidebar/Navigation component.
 * Desktop: Fixed sidebar on the left.
 * Mobile: Top bar with hamburger menu.
 */
import { useState } from "react";
import { useNavigate, useLocation } from "@tanstack/react-router";

type NavButtonProps = {
  label: string;
  isActive: boolean;
  onClick: () => void;
};

const NavButton = ({ label, isActive, onClick }: NavButtonProps) => (
  <button
    onClick={onClick}
    className={`w-full text-left px-4 py-3 rounded-lg font-medium transition-all duration-200 ${
      isActive ? "bg-white text-primary" : "text-white hover:bg-primary-hover"
    }`}
  >
    {label}
  </button>
);

export const Sidebar = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [isMenuOpen, setIsMenuOpen] = useState(false);

  const isActive = (path: string) => location.pathname === path;
  const isAdmin = localStorage.getItem("isAdmin") === "true";

  const handleNavigate = (path: string) => {
    navigate({ to: path });
    setIsMenuOpen(false);
  };

  return (
    <>
      {/* Mobile: Top bar */}
      <div className="md:hidden fixed top-0 left-0 right-0 bg-primary z-50">
        <div className="flex items-center justify-between px-4 py-3">
          <h1 className="text-xl font-bold text-white">Plantcare</h1>
          <button
            onClick={() => setIsMenuOpen(!isMenuOpen)}
            className="text-white p-2"
            aria-label="Toggle menu"
          >
            {isMenuOpen ? (
              <svg
                className="w-6 h-6"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M6 18L18 6M6 6l12 12"
                />
              </svg>
            ) : (
              <svg
                className="w-6 h-6"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M4 6h16M4 12h16M4 18h16"
                />
              </svg>
            )}
          </button>
        </div>

        {/* Mobile dropdown menu */}
        {isMenuOpen && (
          <nav className="px-4 pb-4 flex flex-col gap-2">
            <NavButton
              label="My Account"
              isActive={isActive("/account")}
              onClick={() => handleNavigate("/account")}
            />
            <NavButton
              label="Identify Plant"
              isActive={isActive("/identify")}
              onClick={() => handleNavigate("/identify")}
            />
            <NavButton
              label="My Predictions"
              isActive={isActive("/predictions")}
              onClick={() => handleNavigate("/predictions")}
            />
            {isAdmin && (
              <NavButton
                label="Admin Panel"
                isActive={isActive("/admin")}
                onClick={() => handleNavigate("/admin")}
              />
            )}
          </nav>
        )}
      </div>

      {/* Desktop: Sidebar */}
      <div className="hidden md:flex w-64 h-screen sticky top-0 bg-primary flex-col p-4 shrink-0">
        <div className="mb-8 pt-4">
          <h1 className="text-2xl font-bold text-white text-center">
            Plantcare
          </h1>
        </div>
        <nav className="flex flex-col gap-2">
          <NavButton
            label="My Account"
            isActive={isActive("/account")}
            onClick={() => handleNavigate("/account")}
          />
          <NavButton
            label="Identify Plant"
            isActive={isActive("/identify")}
            onClick={() => handleNavigate("/identify")}
          />
          <NavButton
            label="My Predictions"
            isActive={isActive("/predictions")}
            onClick={() => handleNavigate("/predictions")}
          />
          {isAdmin && (
            <NavButton
              label="Admin Panel"
              isActive={isActive("/admin")}
              onClick={() => handleNavigate("/admin")}
            />
          )}
        </nav>
      </div>
    </>
  );
};
