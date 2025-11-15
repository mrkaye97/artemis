import createFetchClient from "openapi-fetch";
import createClient from "openapi-react-query";
import { paths } from "types/schema";

type AccessToken = string;
export type AccessTokenHeader = {
  accessToken: AccessToken;
};

// In Vite, we use environment variables instead of next/config
export const backendUrl = import.meta.env.DEV
  ? "http://localhost:8000"
  : "https://api.zensearch.jobs";

export const fetchClient = createFetchClient<paths>({
  baseUrl: backendUrl,
});

export const apiClient = createClient(fetchClient);
