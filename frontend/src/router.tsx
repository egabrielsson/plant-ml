import {
  createRouter,
  createRootRoute,
  createRoute,
  Outlet,
} from "@tanstack/react-router";
import { AuthScreen } from "@/screens/AuthScreen";
import { MyAccountScreen } from "@/screens/MyAccountScreen";

// Root layout
const rootRoute = createRootRoute({
  component: () => <Outlet />,
});

// Auth route (landing page)
const authRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/",
  component: AuthScreen,
});

// My Account route
const myAccountRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/account",
  component: MyAccountScreen,
});

// Create route tree
const routeTree = rootRoute.addChildren([authRoute, myAccountRoute]);

// Create and export router
export const router = createRouter({ routeTree });

// Register router types
declare module "@tanstack/react-router" {
  interface Register {
    router: typeof router;
  }
}
