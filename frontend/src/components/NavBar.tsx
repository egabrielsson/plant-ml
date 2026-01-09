/* eslint-disable @typescript-eslint/no-explicit-any */
/**
 * NavBar Component
 */

import React, { useState, useEffect } from "react";
import {
  User as UserIcon,
  Leaf,
  Heart,
  Shield,
  LogOut,
  Menu,
  X,
  Lock,
} from "lucide-react";
import { useNavigate, useLocation } from "@tanstack/react-router";
import { getCurrentUser } from "@/api/auth";

interface NavItemProps {
  path: string;
  label: string;
  icon: any;
  protectedRoute?: boolean;
  adminOnly?: boolean;
  currentPath: string;
  isLoggedIn: boolean;
  isAdmin: boolean;
  onNavigate: (path: string) => void;
}

const NavItem: React.FC<NavItemProps> = ({
  path,
  label,
  icon: Icon,
  protectedRoute = false,
  adminOnly = false,
  currentPath,
  isLoggedIn,
  isAdmin,
  onNavigate,
}) => {
  const isLocked = protectedRoute && !isLoggedIn;
  const isHidden = adminOnly && !isAdmin;
  const isActive = currentPath === path;

  if (isHidden) return null;

  return (
    <button
      onClick={() => onNavigate(path)}
      disabled={isLocked}
      className={`group relative cursor-pointer flex items-center gap-2 px-4 py-2 rounded-full font-medium text-sm transition-all duration-300
        ${
          isActive
            ? "bg-white text-emerald-700 shadow-sm ring-1 ring-black/5"
            : "text-slate-500 hover:text-slate-900 hover:bg-slate-100/50"
        }
        ${isLocked ? "opacity-50 cursor-not-allowed" : ""}  
      `}
    >
      <Icon
        size={16}
        className={`transition-colors ${
          isActive
            ? "text-emerald-600"
            : "text-slate-400 group-hover:text-slate-600"
        }`}
      />
      {label}
      {isLocked && <Lock size={12} className="ml-1 text-slate-400" />}
    </button>
  );
};

export const NavBar: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [userId, setUserId] = useState<string | null>(null);
  const [isAdmin, setIsAdmin] = useState(false);

  useEffect(() => {
    const storedId = localStorage.getItem("userId");
    if (storedId && storedId.length === 16) {
      setUserId(storedId);
      // Fetch admin status from backend, never trust localStorage
      getCurrentUser(storedId)
        .then((user) => setIsAdmin(user.is_admin))
        .catch(() => setIsAdmin(false));
    } else {
      localStorage.removeItem("userId");
      setUserId(null);
      setIsAdmin(false);
    }
  }, [location.pathname]);

  const handleNavigation = (path: string) => {
    const needsAuth = [
      "/identify",
      "/predictions",
      "/account",
      "/admin",
    ].includes(path);

    if (needsAuth && !userId) {
      navigate({ to: "/auth" });
    } else {
      navigate({ to: path });
    }
    setMobileMenuOpen(false);
  };

  const handleLogout = () => {
    localStorage.removeItem("userId");
    navigate({ to: "/auth" });
    setMobileMenuOpen(false);
  };

  return (
    <div className="fixed top-6 inset-x-0 z-50 flex justify-center px-4 pointer-events-none">
      <nav className="w-full max-w-5xl bg-white/75 backdrop-blur-xl border border-white/50 shadow-2xl shadow-slate-200/50 rounded-2xl pointer-events-auto transition-all duration-300">
        <div className="px-2 sm:px-4">
          <div className="flex justify-between h-14 items-center">
            {/* Logo Section */}
            <div
              className="flex items-center gap-3 cursor-pointer pl-2"
              onClick={() => handleNavigation("/")}
            >
              <div className="bg-linear-to-br from-emerald-500 to-teal-600 p-1.5 rounded-lg shadow-sm">
                <Leaf className="text-white" size={18} />
              </div>
              <span className="text-lg font-bold text-emerald-700 tracking-tight">
                PlantCare
              </span>
            </div>

            {/* Desktop Nav Items */}
            <div className="hidden md:flex items-center gap-1 bg-slate-100/50 p-1 rounded-full border border-white/50">
              <NavItem
                path="/identify"
                label="Identify"
                icon={Leaf}
                protectedRoute
                currentPath={location.pathname}
                isLoggedIn={!!userId}
                isAdmin={isAdmin}
                onNavigate={handleNavigation}
              />
              <NavItem
                path="/predictions"
                label="Predictions"
                icon={Heart}
                protectedRoute
                currentPath={location.pathname}
                isLoggedIn={!!userId}
                isAdmin={isAdmin}
                onNavigate={handleNavigation}
              />
              <NavItem
                path="/account"
                label="Account"
                icon={UserIcon}
                protectedRoute
                currentPath={location.pathname}
                isLoggedIn={!!userId}
                isAdmin={isAdmin}
                onNavigate={handleNavigation}
              />
              <NavItem
                path="/admin"
                label="Admin"
                icon={Shield}
                protectedRoute
                adminOnly
                currentPath={location.pathname}
                isLoggedIn={!!userId}
                isAdmin={isAdmin}
                onNavigate={handleNavigation}
              />
            </div>

            {/* User Profile / Auth */}
            <div className="hidden md:flex items-center pl-2 pr-1">
              {userId ? (
                <div className="flex items-center gap-3 pl-4 border-l border-slate-200/50">
                  <div className="flex items-center gap-2">
                    <div className="w-8 h-8 rounded-full bg-linear-to-br from-emerald-400 to-teal-500 flex items-center justify-center shadow-sm">
                      <span className="text-white text-xs font-bold">
                        {userId.slice(0, 2).toUpperCase()}
                      </span>
                    </div>
                    <div className="hidden lg:block text-left leading-tight">
                      <p className="text-xs font-bold text-slate-700">
                        {userId.slice(0, 8)}...
                      </p>
                      <p className="text-[10px] text-slate-500 uppercase tracking-wide">
                        {isAdmin ? "Admin" : "User"}
                      </p>
                    </div>
                  </div>
                  <button
                    onClick={handleLogout}
                    className="p-2 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
                    title="Logout"
                  >
                    <LogOut size={16} />
                  </button>
                </div>
              ) : (
                <button
                  onClick={() => handleNavigation("/auth")}
                  className="px-5 py-2 bg-slate-900 text-white rounded-full font-medium text-sm hover:bg-slate-800 transition-all hover:shadow-lg hover:shadow-slate-900/20 active:scale-95"
                >
                  Sign In
                </button>
              )}
            </div>

            {/* Mobile Menu Button */}
            <div className="md:hidden flex items-center pr-2">
              <button
                onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
                className="text-slate-600 p-2 hover:bg-slate-100 rounded-lg"
              >
                {mobileMenuOpen ? <X size={20} /> : <Menu size={20} />}
              </button>
            </div>
          </div>
        </div>

        {/* Mobile Nav Drawer */}
        {mobileMenuOpen && (
          <div className="md:hidden border-t border-slate-100 bg-white/50 backdrop-blur-xl rounded-b-2xl px-4 py-4 space-y-2 animate-in slide-in-from-top-2">
            <NavItem
              path="/"
              label="Home"
              icon={UserIcon}
              currentPath={location.pathname}
              isLoggedIn={!!userId}
              isAdmin={isAdmin}
              onNavigate={handleNavigation}
            />
            <NavItem
              path="/identify"
              label="Identify"
              icon={Leaf}
              protectedRoute
              currentPath={location.pathname}
              isLoggedIn={!!userId}
              isAdmin={isAdmin}
              onNavigate={handleNavigation}
            />
            <NavItem
              path="/predictions"
              label="My Predictions"
              icon={Heart}
              protectedRoute
              currentPath={location.pathname}
              isLoggedIn={!!userId}
              isAdmin={isAdmin}
              onNavigate={handleNavigation}
            />
            <NavItem
              path="/account"
              label="My Account"
              icon={UserIcon}
              protectedRoute
              currentPath={location.pathname}
              isLoggedIn={!!userId}
              isAdmin={isAdmin}
              onNavigate={handleNavigation}
            />
            <NavItem
              path="/admin"
              label="Admin Portal"
              icon={Shield}
              protectedRoute
              adminOnly
              currentPath={location.pathname}
              isLoggedIn={!!userId}
              isAdmin={isAdmin}
              onNavigate={handleNavigation}
            />
            <div className="pt-4 mt-4 border-t border-slate-200/50">
              {userId ? (
                <button
                  onClick={handleLogout}
                  className="flex items-center gap-2 w-full px-4 py-2 text-red-600 font-medium"
                >
                  <LogOut size={18} /> Sign Out
                </button>
              ) : (
                <button
                  onClick={() => {
                    handleNavigation("/auth");
                    setMobileMenuOpen(false);
                  }}
                  className="w-full px-4 py-3 bg-emerald-600 text-white rounded-xl font-medium text-center shadow-lg shadow-emerald-500/20"
                >
                  Sign In
                </button>
              )}
            </div>
          </div>
        )}
      </nav>
    </div>
  );
};
