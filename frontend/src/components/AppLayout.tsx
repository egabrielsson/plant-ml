/**
 * AppLayout Component
 * The main layout wrapper for the application.
 */
import { Outlet } from "@tanstack/react-router";

export const AppLayout = () => (
  <div className="pt-24 w-full">
    <Outlet />
  </div>
);
