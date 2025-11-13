import {
  infinitePostingsQueryKey,
  useInfinitePostings,
} from "hooks/api/postings";
import React, { useEffect } from "react";
import { JobsPage } from "components/jobs/jobPage";
import { usePostingView } from "hooks/postings/view";
import { useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/router";
import Layout from "components/layouts/layout";

function Jobs() {
  const queryClient = useQueryClient();
  const router = useRouter();

  const { status, since, sortBy } = usePostingView();

  const {
    fetchNextPage,
    hasNextPage,
    isFetchingNextPage: isPostingsFetchingNextPage,
    isLoading: isPostingsLoading,
    isFetching: isPostingsFetching,
    data,
  } = useInfinitePostings({
    body: {
      query_type: "matched",
      limit: 50,
      include: status,
      since,
      sort_by: sortBy,
    },
    enabled: true,
  });

  useEffect(() => {
    queryClient.invalidateQueries({
      queryKey: [infinitePostingsQueryKey],
    });
  }, [queryClient, router]);

  const isLoading = isPostingsLoading;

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
        isPostingsLoading ||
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
