import { Outlet } from "@tanstack/react-router";
import { Sidebar } from "@/components/Sidebar";

export const AppLayout = () => (
  <div className="flex min-h-screen">
    <Sidebar />
    <div className="flex-1 pt-14 md:pt-0 w-full">
      <Outlet />
    </div>
  </div>
);
