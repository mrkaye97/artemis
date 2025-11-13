import { GetServerSideProps } from "next";
import { ParsedUrlQuery } from "querystring";
import React from "react";
import { HeroIconOption } from "components/base/icons";
import { paths } from "types/schema";
import { lookUpCompanyBySlug } from "hooks/api/companies";

type Company =
  paths["/api/companies"]["get"]["responses"]["200"]["content"]["application/json"][0];

import {
  CompanyMetadataLine,
  CompanyPreferenceButtons,
} from "components/jobs/detail";
import Layout from "components/layouts/layout";

export default function CompanyPage({
  companyMetadata,
}: {
  companyMetadata: Company;
}) {
  return (
    <Layout showNav>
      <div className="mt-4 w-full flex-1 flex-col rounded-2xl border border-brand-primary bg-white px-4 py-6 md:px-8">
        <div className="mb-4 flex flex-row items-center justify-center gap-x-4 pt-2">
          <div className="zen-h1">{companyMetadata.name}</div>
        </div>
        <p className="zen-emphasis1 my-1">At a Glance</p>
        <CompanyMetadataLine
          href={companyMetadata.site_url}
          value={companyMetadata.site_url
            .replace("http://", "")
            .replace("https://", "")}
          icon={HeroIconOption.Link}
        />
        {companyMetadata.description && (
          <div className="overflow-y-auto pt-4">
            <p className="zen-emphasis1">Overview</p>
            <p className="zen-body1">{companyMetadata.description}</p>
          </div>
        )}
        <div className="mt-4 gap-y-4 overflow-y-auto">
          <p className="zen-emphasis1 mb-2">Actions</p>
          <CompanyPreferenceButtons
            id={companyMetadata.id}
            name={companyMetadata.name}
          />
        </div>
      </div>
    </Layout>
  );
}

interface IParams extends ParsedUrlQuery {
  company: Company["id"];
}

export const getServerSideProps: GetServerSideProps = async (context) => {
  const { company } = context.params as IParams;

  const { data: companyMetadata, error: companyMetadataError } =
    await lookUpCompanyBySlug({
      slug: company,
    });

  if (companyMetadataError || !companyMetadata) {
    return {
      redirect: {
        permanent: false,
        destination: "/404",
      },
    };
  }

  return {
    props: {
      companyMetadata,
    },
  };
};
