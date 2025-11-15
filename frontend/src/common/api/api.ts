import createFetchClient from "openapi-fetch";
import createClient from "openapi-react-query";
import { paths } from "types/schema";

type AccessToken = string;
export type AccessTokenHeader = {
  accessToken: AccessToken;
};

console.log("API URL:", import.meta.env?.VITE_API_URL)

export const backendUrl =
  import.meta.env?.VITE_API_URL ?? "http://localhost:8000";

export const fetchClient = createFetchClient<paths>({
  baseUrl: backendUrl,
});

export const apiClient = createClient(fetchClient);
