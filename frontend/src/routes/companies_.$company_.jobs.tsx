import { createFileRoute } from "@tanstack/react-router";
import { useInfinitePostings } from "hooks/api/postings";
import { JobsPage } from "components/jobs/jobPage";
import { usePostingView } from "hooks/postings/view";
import Layout from "components/layouts/layout";

function Jobs() {
  const { company } = Route.useParams();
  const { since } = usePostingView();

  const {
    fetchNextPage,
    hasNextPage,
    isFetchingNextPage: isPostingsFetchingNextPage,
    isLoading,
    isFetching: isPostingsFetching,
    data,
  } = useInfinitePostings({
    body: {
      query_type: "single_company",
      limit: 50,
      company_id: company,
      since,
    },
    enabled: company !== "",
  });

  if (isLoading) {
    return <div />;
  }
  return (
    <JobsPage
      showAdditionalMetadata={true}
      postings={data.postings}
      postingCount={data.postingCount}
      fetchNextPage={fetchNextPage}
      hasMore={
        isLoading ||
        isPostingsFetchingNextPage ||
        isPostingsFetching ||
        hasNextPage
      }
    />
  );
}

function CompanyJobsPage() {
  return (
    <Layout showNav>
      <Jobs />
    </Layout>
  );
}

export const Route = createFileRoute("/companies_/$company_/jobs")({
  component: CompanyJobsPage,
});
