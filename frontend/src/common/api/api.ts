import createFetchClient from "openapi-fetch";
import createClient from "openapi-react-query";
import { paths } from "types/schema";
import getConfig from "next/config";

const { serverRuntimeConfig, publicRuntimeConfig } = getConfig();

type AccessToken = string;
export type AccessTokenHeader = {
  accessToken: AccessToken;
};

export const backendUrl =
  process.env.NODE_ENV === "production"
    ? "https://api.zensearch.jobs"
    : serverRuntimeConfig.uri || publicRuntimeConfig.uri;

export const fetchClient = createFetchClient<paths>({
  baseUrl: backendUrl,
});

export const apiClient = createClient(fetchClient);
