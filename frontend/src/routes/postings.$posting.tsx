import { createFileRoute } from "@tanstack/react-router";
import { usePosting } from "hooks/api/postings";
import { JobDetailPageUI } from "components/jobs/pages/detail";
import Layout from "components/layouts/layout";

function Jobs() {
  const { posting } = Route.useParams();

  const { isLoading, data } = usePosting(posting);

  if (!data) {
    return null;
  }

  const postings = data.postings;

  return (
    <JobDetailPageUI
      postings={postings}
      isLoading={isLoading}
      isFetched={true}
      fetchNextPage={() => {}}
    />
  );
}

function PostingPage() {
  return (
    <Layout showNav>
      <Jobs />
    </Layout>
  );
}

export const Route = createFileRoute("/postings/$posting")({
  component: PostingPage,
});
