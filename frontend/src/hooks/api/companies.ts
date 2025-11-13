import { fetchClient } from "common/api/api";

export function lookUpCompanyBySlug({ slug }: { slug: string }) {
  return fetchClient.GET("/api/companies/{id}", {
    params: {
      path: {
        id: slug,
      },
    },
  });
}
