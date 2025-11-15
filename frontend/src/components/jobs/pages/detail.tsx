import { useSearch } from "@tanstack/react-router";
import DetailView from "components/jobs/detail";
import { Skeleton } from "components/ui/skeleton";
import { components } from "types/schema";
import { cn } from "utils";
import { useEffect } from "react";

type Posting = components["schemas"]["PostingWithCompany"];

export function JobDetailPageUI({
  postings,
  isLoading,
  isFetched,
  fetchNextPage,
}: {
  postings: Posting[];
  isLoading: boolean;
  isFetched: boolean;
  fetchNextPage: () => void;
}) {
  const search = useSearch({ strict: false }) as { offset?: string };
  const offset = parseInt(search.offset || "0");
  const activePosting = postings[offset] as Posting | undefined;

  useEffect(() => {
    if (offset > postings.length * 0.8) {
      fetchNextPage();
    }
  }, [offset, postings, fetchNextPage]);

  if (isLoading || !isFetched) {
    return (
      <div className="container flex h-screen w-full flex-col items-center gap-y-2 px-0 py-4 md:px-0">
        <div className={cn("w-full shrink-0 pt-0")}>
          <Skeleton className="h-48 w-full rounded" />
        </div>
        <div className="flex w-full flex-1 flex-row gap-x-2 px-0">
          <Skeleton className="w-full rounded md:w-2/3" />
          <Skeleton className="hidden rounded md:flex md:w-1/3" />
        </div>
      </div>
    );
  }

  if (!activePosting) {
    return <></>;
  }

  return <DetailView posting={activePosting} />;
}
