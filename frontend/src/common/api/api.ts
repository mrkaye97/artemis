import createFetchClient from "openapi-fetch";
import createClient from "openapi-react-query";
import { paths } from "types/schema";
import getConfig from "next/config";

const {  publicRuntimeConfig } = getConfig();

type AccessToken = string;
export type AccessTokenHeader = {
  accessToken: AccessToken;
};

export const backendUrl = publicRuntimeConfig.uri;


export const fetchClient = createFetchClient<paths>({
  baseUrl: backendUrl,
});

export const apiClient = createClient(fetchClient);
