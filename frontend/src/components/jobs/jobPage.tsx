import PostingCard from "components/jobs/postingCard";
import InfiniteScroll from "react-infinite-scroll-component";
import Link from "next/link";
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
  SortByOption,
  sortByOptions,
  sortByOptionToLabel,
  usePostingView,
} from "hooks/postings/view";
import { useRouter } from "next/router";
import { PostingEmptyState } from "./empty";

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
  const router = useRouter();

  return (
    <Select
      onValueChange={(value) => {
        router.push(createNewViewURL(value as T), undefined, { shallow: true });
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

export function JobsPage({
  showAdditionalMetadata,
  postings,
  postingCount,
  fetchNextPage,
  hasMore,
}: JobsPageProps) {
  const { createPostingViewURL, status, since, sortBy } = usePostingView();

  function ScrollingContent() {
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
                  href={createPostingViewURL({
                    view: "detail",
                    anonymousId: p.id,
                  })}
                  rel="noopener noreferrer"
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

  const content =
    postings.length === 0 ? (
      <PostingEmptyState isEmpty />
    ) : (
      <ScrollingContent />
    );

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
                    sortBy,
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
                    sortBy,
                  })
                }
                options={sinceOptions}
                current={since}
                labelTransformer={sinceOptionToLabel}
                fallbackValue="all"
                triggerLabel="Post date"
              />
              <SortOrFilterDropdown
                createNewViewURL={(value) =>
                  createPostingViewURL({
                    view: "list",
                    status,
                    since,
                    sortBy: value as SortByOption,
                  })
                }
                options={sortByOptions}
                current={sortBy}
                labelTransformer={sortByOptionToLabel}
                fallbackValue="best_match"
                triggerLabel="Sort by"
              />
            </div>
          </div>
        )}
        {content}
      </div>
      {postings.length > 0 && postings.length <= 5 && <PostingEmptyState />}
    </div>
  );
}
