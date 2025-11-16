import PostingCard from "components/jobs/postingCard";
import PostingCardSkeleton from "components/jobs/postingCardSkeleton";
import InfiniteScroll from "react-infinite-scroll-component";
import { Link } from "@tanstack/react-router";
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "components/ui/select";
import { components } from "types/schema";
import {
  InteractionStatus,
  interactionStatusOptions,
  interactionStatusToLabel,
  SinceOption,
  sinceOptions,
  sinceOptionToLabel,
  usePostingView,
} from "hooks/postings/view";
import { useNavigate } from "@tanstack/react-router";
import { usePreferencesDrawer } from "components/layouts/layout";
import { Button } from "components/ui/button";
import { Cog, LoaderCircle } from "lucide-react";

type Posting = components["schemas"]["PostingWithCompany"];

type LoggedInWithMetadataProps = {
  showAdditionalMetadata: true;
  postings: (Posting | undefined)[];
  postingCount: number;
  fetchNextPage: () => void;
  hasMore: boolean;
};

type LoggedInWithoutMetadataProps = {
  showAdditionalMetadata: false;
  postings: (Posting | undefined)[];
  postingCount?: never;
  fetchNextPage: () => void;
  hasMore: boolean;
};

type JobsPageProps = LoggedInWithMetadataProps | LoggedInWithoutMetadataProps;

type SortOrFilterDropdownProps<T> = {
  createNewViewURL: (value: T) => string;
  options: T[];
  current: T;
  labelTransformer: (value: T) => string;
  fallbackValue: T;
  triggerLabel: string;
};

function SortOrFilterDropdown<T extends string>({
  createNewViewURL,
  options,
  current,
  labelTransformer,
  fallbackValue,
  triggerLabel,
}: SortOrFilterDropdownProps<T>) {
  const navigate = useNavigate();

  return (
    <Select
      onValueChange={(value) => {
        // Note: Tanstack Router handles navigation differently - we could use search params
        // For now, keeping simple navigation without shallow routing
        navigate({ to: createNewViewURL(value as T) });
      }}
    >
      <SelectTrigger
        label={triggerLabel}
        className="flex h-12 w-full grow lg:w-[260px]"
      >
        <SelectValue
          placeholder={labelTransformer(
            options.find((s) => s === current) || fallbackValue,
          )}
        />
      </SelectTrigger>
      <SelectContent>
        <SelectGroup>
          {options.map((value) => (
            <SelectItem key={value} value={value}>
              {labelTransformer(value)}
            </SelectItem>
          ))}
        </SelectGroup>
      </SelectContent>
    </Select>
  );
}

function EmptyState() {
  const { setIsOpen: setPreferencesOpen } = usePreferencesDrawer();

  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      <div className="max-w-md space-y-4">
        <h3 className="text-xl font-semibold text-content-primary">
          No job matches found
        </h3>
        <p className="text-content-secondary">
          To start receiving job matches, please set up your preferences. At
          minimum, you'll need to specify:
        </p>
        <ul className="space-y-2 text-left text-content-secondary">
          <li className="flex items-start">
            <span className="mr-2">•</span>
            <span>Country preference</span>
          </li>
          <li className="flex items-start">
            <span className="mr-2">•</span>
            <span>Work environment (remote, hybrid, or on-site)</span>
          </li>
          <li className="flex items-start">
            <span className="mr-2">•</span>
            <span>Employment type (full-time, part-time, contract, etc.)</span>
          </li>
        </ul>
        <div className="pt-4">
          <Button
            onClick={() => setPreferencesOpen(true)}
            className="bg-accent-lime px-6 py-3 text-sm font-medium text-black transition-colors hover:bg-accent-sage/90"
          >
            Set up preferences
          </Button>
        </div>
      </div>
    </div>
  );
}

export function JobsPageLoadingState() {
  const { createPostingViewURL, status, since } = usePostingView();

  return (
    <div className="mb-10 flex flex-col">
      <div className="flex flex-col gap-y-2">
        <div className="flex w-full flex-col items-start justify-between gap-2 lg:flex-row lg:items-end">
          <div>
            <p className="pt-4 text-lg font-medium md:pt-0 lg:text-xl lg:font-semibold">
              <LoaderCircle className="mr-2 inline-block size-8 animate-spin text-content-secondary" />
            </p>
          </div>
          <div className="flex flex-col items-start gap-2 self-stretch pt-3 lg:flex-row">
            <SortOrFilterDropdown
              createNewViewURL={(value) =>
                createPostingViewURL({
                  view: "list",
                  status: value as InteractionStatus,
                  since,
                })
              }
              options={interactionStatusOptions}
              current={status}
              labelTransformer={interactionStatusToLabel}
              fallbackValue="all"
              triggerLabel="Status"
            />
            <SortOrFilterDropdown
              createNewViewURL={(value) =>
                createPostingViewURL({
                  view: "list",
                  status,
                  since: value as SinceOption,
                })
              }
              options={sinceOptions}
              current={since}
              labelTransformer={sinceOptionToLabel}
              fallbackValue="all"
              triggerLabel="Post date"
            />
          </div>
        </div>
        <div className="container flex flex-col gap-y-2 p-0">
          {[...Array(5)].map((_, i) => (
            <div key={i}>
              <PostingCardSkeleton />
              <div className="h-2"></div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function JobsPage({
  showAdditionalMetadata,
  postings,
  postingCount,
  fetchNextPage,
  hasMore,
}: JobsPageProps) {
  const { createPostingViewURL, status, since } = usePostingView();

  function ScrollingContent() {
    if (postings.length === 0) {
      return <EmptyState />;
    }

    return (
      <InfiniteScroll
        dataLength={postings.length}
        next={() => {
          fetchNextPage();
        }}
        hasMore={hasMore || false}
        loader={<div />}
      >
        <div className="container flex flex-col p-0">
          {postings.map(
            (p) =>
              p && (
                <Link
                  key={p.id}
                  to="/postings/$posting"
                  params={{ posting: p.id }}
                  target="_blank"
                >
                  <PostingCard
                    key={p.id}
                    posting={p}
                    includeEmptyDiv={true}
                    view="list"
                  />
                </Link>
              ),
          )}
        </div>
      </InfiniteScroll>
    );
  }

  return (
    <div className="mb-10 flex flex-col">
      <div className="flex flex-col gap-y-2">
        {showAdditionalMetadata && (
          <div className="flex w-full flex-col items-start justify-between gap-2 lg:flex-row lg:items-end">
            <div>
              <p className="pt-4 text-lg font-medium md:pt-0 lg:text-xl lg:font-semibold">
                {postingCount} job matches
              </p>
            </div>
            <div className="flex flex-col items-start gap-2 self-stretch pt-3 lg:flex-row">
              <SortOrFilterDropdown
                createNewViewURL={(value) =>
                  createPostingViewURL({
                    view: "list",
                    status: value as InteractionStatus,
                    since,
                  })
                }
                options={interactionStatusOptions}
                current={status}
                labelTransformer={interactionStatusToLabel}
                fallbackValue="all"
                triggerLabel="Status"
              />
              <SortOrFilterDropdown
                createNewViewURL={(value) =>
                  createPostingViewURL({
                    view: "list",
                    status,
                    since: value as SinceOption,
                  })
                }
                options={sinceOptions}
                current={since}
                labelTransformer={sinceOptionToLabel}
                fallbackValue="all"
                triggerLabel="Post date"
              />
            </div>
          </div>
        )}
        <ScrollingContent />{" "}
      </div>
    </div>
  );
}
