"use client";

import Layout from "./layout";
import "../styles/global.css";
import { Inter } from "next/font/google";
import Script from "next/script";
import React, { StrictMode, useEffect, useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ReactQueryDevtools } from "@tanstack/react-query-devtools";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      throwOnError: () => {
        return true;
      },
      refetchOnWindowFocus: false,
    },
    mutations: {
      throwOnError: () => {
        return true;
      },
    },
  },
});
const ReactQueryDevtoolsProduction = React.lazy(() =>
  import("@tanstack/react-query-devtools/build/modern/production.js").then(
    (d) => ({
      default: d.ReactQueryDevtools,
    }),
  ),
);

const inter = Inter({
  subsets: ["latin"],
  weight: ["300", "400", "500", "600", "700"],
});

import { ComponentType } from "react";
import ErrorPage from "components/errors/errorPage";
import ErrorBoundary from "components/errorBoundary";
import { AuthProvider } from "hooks/auth/auth";

type AppProps = {
  Component: ComponentType;
  pageProps: object;
};

function App({ Component, pageProps }: AppProps) {
  const [showDevtools, setShowDevtools] = useState(false);

  useEffect(() => {
    // @ts-expect-error - This is a devtools hook
    window.toggleDevtools = () => setShowDevtools((old) => !old);
  }, []);

  return (
    <div className={inter.className + " min-h-dvh"}>
      <QueryClientProvider client={queryClient}>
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
            <StrictMode>
              <ReactQueryDevtools initialIsOpen={false} />
              {showDevtools && (
                <React.Suspense fallback={null}>
                  <ReactQueryDevtoolsProduction />
                </React.Suspense>
              )}{" "}
              <main>
                <Layout>
                  <Script src="https://www.googletagmanager.com/gtag/js?id=G-J4CH9BY1RY" />
                  <Script id="google-analytics">
                    {`
                window.dataLayer = window.dataLayer || [];
                function gtag(){dataLayer.push(arguments);}
                gtag('js', new Date());
                gtag('config', 'G-J4CH9BY1RY');
              `}
                  </Script>
                  <Component {...pageProps} />
                </Layout>
              </main>
            </StrictMode>{" "}
          </ErrorBoundary>
        </AuthProvider>
      </QueryClientProvider>
    </div>
  );
}

export default App;
