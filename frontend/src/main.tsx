import React, { StrictMode } from 'react'
import ReactDOM from 'react-dom/client'
import { RouterProvider, createRouter } from '@tanstack/react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ReactQueryDevtools } from '@tanstack/react-query-devtools'
import { AuthProvider } from 'hooks/auth/auth'
import ErrorBoundary from 'components/errorBoundary'
import ErrorPage from 'components/errors/errorPage'
import '../styles/global.css'
import '@fontsource/inter/300.css'
import '@fontsource/inter/400.css'
import '@fontsource/inter/500.css'
import '@fontsource/inter/600.css'
import '@fontsource/inter/700.css'

// Import the generated route tree
import { routeTree } from './routeTree.gen'

// Create a QueryClient instance
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      throwOnError: () => {
        return true
      },
      refetchOnWindowFocus: false,
    },
    mutations: {
      throwOnError: () => {
        return true
      },
    },
  },
})

// React Query Devtools for production
const ReactQueryDevtoolsProduction = React.lazy(() =>
  import('@tanstack/react-query-devtools/build/modern/production.js').then(
    (d) => ({
      default: d.ReactQueryDevtools,
    }),
  ),
)

// Create a new router instance
const router = createRouter({
  routeTree,
  defaultPreload: 'intent',
})

// Register the router instance for type safety
declare module '@tanstack/react-router' {
  interface Register {
    router: typeof router
  }
}

// Add Google Analytics
const loadGoogleAnalytics = () => {
  const script1 = document.createElement('script')
  script1.src = 'https://www.googletagmanager.com/gtag/js?id=G-J4CH9BY1RY'
  script1.async = true
  document.head.appendChild(script1)

  const script2 = document.createElement('script')
  script2.innerHTML = `
    window.dataLayer = window.dataLayer || [];
    function gtag(){dataLayer.push(arguments);}
    gtag('js', new Date());
    gtag('config', 'G-J4CH9BY1RY');
  `
  document.head.appendChild(script2)
}

// Load Google Analytics
loadGoogleAnalytics()

// App Component with devtools state
function App() {
  const [showDevtools, setShowDevtools] = React.useState(false)

  React.useEffect(() => {
    // @ts-expect-error - This is a devtools hook
    window.toggleDevtools = () => setShowDevtools((old: boolean) => !old)
  }, [])

  return (
    <StrictMode>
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
            <ReactQueryDevtools initialIsOpen={false} />
            {showDevtools && (
              <React.Suspense fallback={null}>
                <ReactQueryDevtoolsProduction />
              </React.Suspense>
            )}
            <RouterProvider router={router} />
          </ErrorBoundary>
        </AuthProvider>
      </QueryClientProvider>
    </StrictMode>
  )
}

// Render the app
const rootElement = document.getElementById('root')!
if (!rootElement.innerHTML) {
  const root = ReactDOM.createRoot(rootElement)
  root.render(<App />)
}
