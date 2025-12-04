import { createRootRoute, Outlet } from "@tanstack/react-router";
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
            errorText="We've been notified and are on it!"
            onButtonClick={() => window.location.reload()}
          />
        }
      >
        <Toaster />
        <Outlet />
      </ErrorBoundary>
    </AuthProvider>
  ),
  notFoundComponent: () => (
    <ErrorPage
      statusCode={404}
      buttonText="Back to your search"
      onButtonClick={() => window.location.reload()}
    />
  ),
});
