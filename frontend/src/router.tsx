import {
  createRouter,
  createRootRoute,
  createRoute,
  Outlet,
} from "@tanstack/react-router";
import { AuthScreen } from "@/screens/AuthScreen";
import { MyAccountScreen } from "@/screens/MyAccountScreen";
import { ScanPlantScreen } from "@/screens/ScanPlantScreen";
import { AdminScreen } from "@/screens/AdminScreen";
import { AppLayout } from "@/components/AppLayout";
import { MyPredictionsScreen } from "@/screens/MyPredictionsScreen";

// Root layout
const rootRoute = createRootRoute({
  component: () => <Outlet />,
});

// Auth route (landing page - no sidebar)
const authRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/",
  component: AuthScreen,
});

// App layout route (with sidebar)
const appLayoutRoute = createRoute({
  getParentRoute: () => rootRoute,
  id: "app",
  component: AppLayout,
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
});

// Create route tree
const routeTree = rootRoute.addChildren([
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
