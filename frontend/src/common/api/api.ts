import createFetchClient from "openapi-fetch";
import createClient from "openapi-react-query";
import { paths } from "types/schema";

export const isDev = import.meta.env.MODE === "development";
export const backendUrl = import.meta.env.VITE_API_URL;

export const fetchClient = createFetchClient<paths>({
  baseUrl: backendUrl,
});

fetchClient.use({
  onResponse: ({ request, response }) => {
    if (response.status === 401 && request.headers.has("Authorization")) {
      localStorage.removeItem("artemis_auth_token");
      window.location.assign("/login");
    }
  },
});

export const apiClient = createClient(fetchClient);
