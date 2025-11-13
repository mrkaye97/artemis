import { useMemo } from "react";
import { components } from "types/schema";
import type { InfiniteData } from "@tanstack/react-query";

type Posting = components["schemas"]["PostingWithCompany"];

type Response =
  | InfiniteData<
      | {
          postings: components["schemas"]["PostingWithCompany"][];
          total: number;
        }
      | undefined,
      unknown
    >
  | undefined;

export function useCleanPostingData(response: Response) {
  const postings = useMemo(
    () =>
      (response?.pages || [])
        .map((p) => p?.postings)
        .flat()
        .filter((p): p is Posting => p !== undefined),
    [response],
  );

  const postingCount = response?.pages.at(0)?.total || 0;

  return {
    postings,
    postingCount,
  };
}
