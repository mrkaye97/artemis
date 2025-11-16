import { createFileRoute } from "@tanstack/react-router";
import { ExternalLink } from "lucide-react";
import { useCompany } from "hooks/api/companies";

import {
  CompanyMetadataLine,
  CompanyPreferenceButtons,
} from "components/jobs/detail";
import Layout from "components/layouts/layout";
import { CompanyFavicon } from "components/jobs/postingCard";

function CompanyPage() {
  const { company } = Route.useParams();

  const { data: companyMetadata, isLoading, isError } = useCompany(company);

  if (isLoading || !companyMetadata || isError) {
    return <div />;
  }

  return (
    <Layout>
      <div className="mt-4 w-full flex-1 flex-col rounded-lg border border-brand-700 bg-surface-50 px-4 py-6 shadow-card md:px-8">
        <div className="mb-4 flex flex-row items-center justify-center gap-x-4 pt-2">
          <CompanyFavicon
            faviconKey={companyMetadata.favicon_external_key}
            companyName={companyMetadata.name}
          />
          <div className="artemis-h1">{companyMetadata.name}</div>
        </div>
        <p className="artemis-emphasis1 my-1">At a Glance</p>
        <CompanyMetadataLine
          href={companyMetadata.site_url}
          value={companyMetadata.site_url
            .replace("http://", "")
            .replace("https://", "")}
          icon={ExternalLink}
        />
        {companyMetadata.description && (
          <div className="overflow-y-auto pt-4">
            <p className="artemis-emphasis1">Overview</p>
            <p className="artemis-body1">{companyMetadata.description}</p>
          </div>
        )}
        <div className="mt-4 gap-y-4 overflow-y-auto">
          <p className="artemis-emphasis1 mb-2">Actions</p>
          <CompanyPreferenceButtons
            id={companyMetadata.id}
            name={companyMetadata.name}
          />
        </div>
      </div>
    </Layout>
  );
}

export const Route = createFileRoute("/companies/$company")({
  component: CompanyPage,
});
