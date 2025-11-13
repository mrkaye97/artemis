import { useInfinitePostings } from "hooks/api/postings";
import React, { useEffect, useState } from "react";
import { JobsPage } from "components/jobs/jobPage";
import { usePostingView } from "hooks/postings/view";
import { usePathname } from "next/navigation";
import Layout from "components/layouts/layout";

function Jobs() {
  const { since } = usePostingView();

  const pathname = usePathname();
  const [slug, setSlug] = useState("");

  useEffect(() => {
    const slugLocal = pathname.split("/")[2];
    setSlug(slugLocal);
  }, []);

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
      company_id: slug,
      since,
    },
    enabled: slug !== "",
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

export default function Page() {
  return (
    <Layout showNav>
      <Jobs />
    </Layout>
  );
}
