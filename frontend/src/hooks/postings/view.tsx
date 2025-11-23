import { useLocation, useSearch } from "@tanstack/react-router";
import { components } from "types/schema";

export type InteractionStatus =
  | "saved"
  | "excluded"
  | "all"
  | "favorite_companies";
export type SinceOption = components["schemas"]["PostingPostedAtFilterOption"];

export type PostingView = "list" | "detail";
type PostingViewURLProps =
  | {
      view: "list";
      status: InteractionStatus;
      since: SinceOption;
      id?: never;
    }
  | {
      view: "detail";
      status?: never;
      since?: never;
      id: string;
    };

export const sinceOptions: SinceOption[] = [
  "all",
  "one_day",
  "two_days",
  "one_week",
  "one_month",
];
export const interactionStatusOptions: InteractionStatus[] = [
  "all",
  "saved",
  "excluded",
  "favorite_companies",
];

function isSinceOption(value: string): value is SinceOption {
  return sinceOptions.includes(value as SinceOption);
}

function parseSinceOption(value: string | null | undefined): SinceOption {
  if (value === null || value === undefined) {
    return "one_week";
  }

  return isSinceOption(value) ? value : "one_week";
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

export function interactionStatusToLabel(status: InteractionStatus) {
  switch (status) {
    case "all":
      return "All";
    case "saved":
      return "Saved";
    case "excluded":
      return "Excluded";
    case "favorite_companies":
      return "Favorite Companies";
  }
}

export function usePostingView() {
  const location = useLocation();
  const search = useSearch({ strict: false }) as {
    status?: string;
    since?: string;
  };
  const statusParam = search.status || null;
  const sinceParam = search.since || null;

  const path = location.pathname;

  const currentInteractionStatus = parseInteractionStatus(statusParam);
  const currentSince = parseSinceOption(sinceParam);

  const createPostingViewURL = ({
    view,
    status,
    since,
    id = undefined,
  }: PostingViewURLProps) => {
    if (view === "list") {
      return `${path}?status=${status}&since=${since}`;
    } else {
      return `/postings/${id}`;
    }
  };

  return {
    status: currentInteractionStatus,
    since: currentSince,
    createPostingViewURL,
  };
}
