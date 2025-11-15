import { createRootRoute, Outlet } from "@tanstack/react-router";
import { TanStackRouterDevtools } from "@tanstack/router-devtools";
import { Toaster } from "components/ui/toaster";
import { AuthProvider } from "hooks/auth/auth";
import ErrorBoundary from "components/errorBoundary";
import ErrorPage from "components/errors/errorPage";

export const Route = createRootRoute({
  component: () => (
    <AuthProvider>
      <ErrorBoundary
        fallback={
          <ErrorPage
            statusCode={500}
            buttonText="Back to your search"
            errorText="An unexpected break is a great opportunity to remember how awesome you are"
            onButtonClick={() => window.location.reload()}
          />
        }
      >
        <Toaster />
        <Outlet />
        <TanStackRouterDevtools />
      </ErrorBoundary>
    </AuthProvider>
  ),
});
