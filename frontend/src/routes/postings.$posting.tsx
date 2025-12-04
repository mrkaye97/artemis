import { createFileRoute } from "@tanstack/react-router";
import { usePosting } from "hooks/api/postings";
import { JobDetailPageUI } from "components/jobs/pages/detail";

function PostingDetail() {
  const { posting } = Route.useParams();

  const { isLoading, data } = usePosting(posting);

  const postings = data?.postings || [];

  return (
    <JobDetailPageUI
      postings={postings}
      isLoading={isLoading}
      isFetched={!isLoading && !!data}
      fetchNextPage={() => {}}
    />
  );
}

export const Route = createFileRoute("/postings/$posting")({
  component: PostingDetail,
});
