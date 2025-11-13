import { usePathname, useSearchParams } from "next/navigation";
import { components } from "types/schema";

export type InteractionStatus = "saved" | "excluded" | "all";
export type SinceOption = components["schemas"]["PostingPostedAtFilterOption"];
export type SortByOption = components["schemas"]["PostingSortOrder"];

export type PostingView = "list" | "detail";
type PostingViewURLProps =
  | {
      view: "list";
      status: InteractionStatus;
      since: SinceOption;
      anonymousId?: never;
      sortBy: SortByOption;
    }
  | {
      view: "detail";
      status?: never;
      since?: never;
      anonymousId: string;
      sortBy?: never;
    };

export const sinceOptions: SinceOption[] = [
  "all",
  "one_day",
  "two_days",
  "one_week",
  "one_month",
];
export const sortByOptions: SortByOption[] = ["best_match", "most_recent"];
export const interactionStatusOptions: InteractionStatus[] = [
  "all",
  "saved",
  "excluded",
];

function isSinceOption(value: string): value is SinceOption {
  return sinceOptions.includes(value as SinceOption);
}

function parseSinceOption(value: string | null | undefined): SinceOption {
  if (value === null || value === undefined) {
    return "all";
  }

  return isSinceOption(value) ? value : "all";
}

function isSortByOption(value: string): value is SortByOption {
  return sortByOptions.includes(value as SortByOption);
}

function parseSortByOption(value: string | null | undefined): SortByOption {
  if (value === null || value === undefined) {
    return "best_match";
  }

  return isSortByOption(value) ? value : "best_match";
}

function isInteractionStatus(value: string): value is InteractionStatus {
  return interactionStatusOptions.includes(value as InteractionStatus);
}

function parseInteractionStatus(
  value: string | null | undefined,
): InteractionStatus {
  if (value === null || value === undefined) {
    return "all";
  }

  return isInteractionStatus(value) ? value : "all";
}

export function sinceOptionToLabel(since: SinceOption) {
  switch (since) {
    case "all":
      return "All";
    case "one_day":
      return "Last 24 hours";
    case "two_days":
      return "Last 48 hours";
    case "one_week":
      return "Last week";
    case "one_month":
      return "Last month";
  }
}

export function sortByOptionToLabel(sortBy: SortByOption) {
  switch (sortBy) {
    case "best_match":
      return "Best match";
    case "most_recent":
      return "Most recent";
  }
}

export function interactionStatusToLabel(status: InteractionStatus) {
  switch (status) {
    case "all":
      return "All";
    case "saved":
      return "Saved";
    case "excluded":
      return "Excluded";
  }
}

export function usePostingView() {
  const searchParams = useSearchParams();
  const statusParam = searchParams.get("status");
  const sinceParam = searchParams.get("since");
  const sortByParam = searchParams.get("sortBy");

  const path = usePathname();

  const currentInteractionStatus = parseInteractionStatus(statusParam);
  const currentSince = parseSinceOption(sinceParam);
  const currentSortBy = parseSortByOption(sortByParam);

  const createPostingViewURL = ({
    view,
    status,
    since,
    sortBy,
    anonymousId,
  }: PostingViewURLProps) => {
    if (view === "list") {
      return `${path}?status=${status}&since=${since}&sortBy=${sortBy}`;
    } else {
      return `/postings/${anonymousId}`;
    }
  };

  return {
    status: currentInteractionStatus,
    since: currentSince,
    sortBy: currentSortBy,
    createPostingViewURL,
  };
}
