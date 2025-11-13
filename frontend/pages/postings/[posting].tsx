import { usePosting } from "hooks/api/postings";
import { JobDetailPageUI } from "components/jobs/pages/detail";
import { usePathname } from "next/navigation";
import Layout from "components/layouts/layout";

function Jobs() {
  const path = usePathname().split("/");

  const anonymousId = path[path.length - 1];

  const { isLoading, data } = usePosting(anonymousId);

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

export default function Page() {
  return (
    <Layout showNav>
      <Jobs />
    </Layout>
  );
}
