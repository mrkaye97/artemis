import { createRootRoute, Outlet, useLocation } from "@tanstack/react-router";
import { Toaster } from "components/ui/toaster";
import { AuthProvider } from "hooks/auth/auth";
import ErrorBoundary from "components/errorBoundary";
import ErrorPage from "components/errors/errorPage";
import Layout from "components/layouts/layout";

function Error500() {
  return (
    <ErrorPage
      statusCode={500}
      buttonText="Back to your search"
      errorText="We've been notified and are on it!"
      onButtonClick={() => window.location.reload()}
    />
  );
}

function RootComponent() {
  const location = useLocation();
  const noLayoutPaths = ["/login", "/signup"];
  const shouldShowLayout = !noLayoutPaths.includes(location.pathname);

  return (
    <AuthProvider>
      <ErrorBoundary
        fallback={
          shouldShowLayout ? (
            <Layout>
              <Error500 />
            </Layout>
          ) : (
            <Error500 />
          )
        }
      >
        <Toaster />
        {shouldShowLayout ? (
          <Layout>
            <Outlet />
          </Layout>
        ) : (
          <Outlet />
        )}
      </ErrorBoundary>
    </AuthProvider>
  );
}

export const Route = createRootRoute({
  component: RootComponent,
  notFoundComponent: () => (
    <ErrorPage
      statusCode={404}
      buttonText="Back to your search"
      onButtonClick={() => window.location.reload()}
    />
  ),
});
