import {
  createRouter,
  createRootRoute,
  createRoute,
  Outlet,
  redirect,
} from "@tanstack/react-router";
import { LandingScreen } from "@/screens/LandingScreen";
import { AuthScreen } from "@/screens/AuthScreen";
import { MyAccountScreen } from "@/screens/MyAccountScreen";
import { ScanPlantScreen } from "@/screens/ScanPlantScreen";
import { AdminScreen } from "@/screens/AdminScreen";
import { AppLayout } from "@/components/AppLayout";
import { MyPredictionsScreen } from "@/screens/MyPredictionsScreen";
import { NavBar } from "@/components/NavBar";
import { getCurrentUser } from "./api/auth";

// Root layout with NavBar
const rootRoute = createRootRoute({
  component: () => (
    <div className="min-h-screen">
      <NavBar />
      <Outlet />
    </div>
  ),
});

// Landing page
const landingRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/",
  component: LandingScreen,
});

// Auth route
const authRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/auth",
  component: AuthScreen,
  beforeLoad: () => {
    const userId = localStorage.getItem("userId");
    if (userId && userId.length === 16) {
      throw redirect({ to: "/identify" });
    }
  },
});

// App layout route (container for protected routes)
const appLayoutRoute = createRoute({
  getParentRoute: () => rootRoute,
  id: "app",
  component: AppLayout,
  beforeLoad: () => {
    const userId = localStorage.getItem("userId");
    if (!userId) {
      throw redirect({ to: "/auth" });
    }
  },
});

// My Account route
const myAccountRoute = createRoute({
  getParentRoute: () => appLayoutRoute,
  path: "/account",
  component: MyAccountScreen,
});

// Identify Plant route
const identifyRoute = createRoute({
  getParentRoute: () => appLayoutRoute,
  path: "/identify",
  component: ScanPlantScreen,
});

// My Predictions route
const myPredictionsRoute = createRoute({
  getParentRoute: () => appLayoutRoute,
  path: "/predictions",
  component: MyPredictionsScreen,
});

// Admin route
const adminRoute = createRoute({
  getParentRoute: () => appLayoutRoute,
  path: "/admin",
  component: AdminScreen,
  beforeLoad: () => {
    const user = getCurrentUser(localStorage.getItem("userId") || "");
    const isAdmin = user.then((u) => u?.is_admin).catch(() => false);
    if (!isAdmin) {
      throw redirect({ to: "/account" });
    }
  },
});

// Create route tree
const routeTree = rootRoute.addChildren([
  landingRoute,
  authRoute,
  appLayoutRoute.addChildren([
    myAccountRoute,
    identifyRoute,
    myPredictionsRoute,
    adminRoute,
  ]),
]);

// Create and export router
export const router = createRouter({ routeTree });

// Register router types
declare module "@tanstack/react-router" {
  interface Register {
    router: typeof router;
  }
}
