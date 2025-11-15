import Image from "next/image";
import { components } from "types/schema";
import { HeroIconOption, HeroIcon } from "components/base/icons";
import { Button } from "components/ui/button";
import createLocationText from "common/location/postingLocation";
import {
  areDatesMoreThanTwoWeeksApart,
  isDateWithinThreeDays,
  reformatDate,
} from "common/dates/dateMunging";
import { Badge } from "components/ui/badge";
import Link from "next/link";
import { useApplications } from "hooks/api/applications";
import React, { useEffect, useState } from "react";
import {
  InteractionStatus,
  PostingView,
  usePostingView,
} from "hooks/postings/view";
import { useQueryClient } from "@tanstack/react-query";
import { infinitePostingsQueryKey } from "hooks/api/postings";
import { useAuth } from "hooks/auth/auth";
import {
  TooltipProvider,
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "components/ui/tooltip";
import { backendUrl } from "common/api/api";

type Posting = components["schemas"]["PostingWithCompany"];
type PostingResponse = components["schemas"]["PostingResponse"];
type Status = "saved" | "excluded" | null;

type PostingCardProps = {
  posting: Posting;
};

type IconButtonProps = {
  iconOption: HeroIconOption;
  onClick: React.MouseEventHandler<HTMLButtonElement>;
  classes?: string[];
  title?: string;
};

export function IconButton({
  iconOption,
  onClick,
  classes = [],
  title,
}: IconButtonProps) {
  // Create the button element that will be used with or without tooltip
  const buttonElement = (
    <Button variant="outlined" onClick={onClick} className="px-3">
      <HeroIcon option={iconOption} classes={classes} />
    </Button>
  );

  // If there's a title, wrap the button in a tooltip
  if (title) {
    return (
      <TooltipProvider delayDuration={1000}>
        <Tooltip>
          <TooltipTrigger asChild>{buttonElement}</TooltipTrigger>
          <TooltipContent>
            <p>{title}</p>
          </TooltipContent>
        </Tooltip>
      </TooltipProvider>
    );
  }

  // Otherwise just return the button
  return buttonElement;
}

export function CompanyFavicon({
  faviconKey,
}: {
  faviconKey: string | null | undefined;
}) {
  if (!faviconKey) {
    return (
      <HeroIcon
        option={HeroIconOption.BuildingStorefrontSolid}
        classes={["h-[32px] w-[32px]"]}
      />
    );
  }

  const url = `${backendUrl}/api/cdn/artemis/${faviconKey}`;

  return <Image src={url} alt="" width={32} height={32} unoptimized />;
}

function formatSalary({ posting }: { posting: Posting }) {
  if (
    posting.salary__minimum &&
    posting.salary__maximum &&
    posting.salary__maximum > 10_000 &&
    posting.salary__minimum > 10_000 &&
    posting.salary__minimum <= posting.salary__maximum
  ) {
    return `\$${Math.round(
      posting.salary__minimum / 1000,
    )}k - \$${Math.round(posting.salary__maximum / 1000)}k`;
  } else if (
    posting.salary__minimum &&
    !posting.salary__maximum &&
    posting.salary__minimum > 10_000
  ) {
    return `\$${Math.round(posting.salary__minimum / 1000)}k`;
  }
}

function InteractionButtons({
  posting,
  onStatusClick,
  status,
}: PostingCardProps & {
  onStatusClick: (targetStatus: Status) => void;
  status: Status;
  view: PostingView;
}) {
  const { createMutation, deleteMutation } = useApplications();
  const { createAuthHeader } = useAuth();

  return (
    <div className="flex flex-row items-center gap-x-2">
      {status === "excluded" ? (
        <IconButton
          iconOption={HeroIconOption.NoSymbol}
          onClick={async (event) => {
            event.stopPropagation();
            event.preventDefault();

            onStatusClick(null);

            deleteMutation.mutateAsync({
              params: {
                path: {
                  posting_id: posting.id,
                },
              },
              headers: createAuthHeader(),
            });
          }}
        />
      ) : (
        <IconButton
          iconOption={HeroIconOption.NoSymbol}
          onClick={async (event) => {
            event.stopPropagation();
            event.preventDefault();

            onStatusClick("excluded");

            createMutation.mutateAsync({
              body: {
                posting_id: posting.id,
                status: "Excluded",
              },
              headers: createAuthHeader(),
            });
          }}
        />
      )}
      {status === "saved" ? (
        <IconButton
          iconOption={HeroIconOption.BookmarkSolid}
          onClick={async (event) => {
            event.stopPropagation();
            event.preventDefault();
            onStatusClick(null);

            deleteMutation.mutateAsync({
              params: {
                path: {
                  posting_id: posting.id,
                },
              },
              headers: createAuthHeader(),
            });
          }}
          classes={["fill-red"]}
        />
      ) : (
        <IconButton
          iconOption={HeroIconOption.BookmarkOutlined}
          onClick={async (event) => {
            event.stopPropagation();
            event.preventDefault();

            onStatusClick("saved");
            createMutation.mutateAsync({
              body: {
                posting_id: posting.id,
                status: "Saved",
              },
              headers: createAuthHeader(),
            });
          }}
        />
      )}
      <Link
        href={posting.link_href}
        target={"_blank"}
        rel={"noopener noreferrer"}
      >
        <Button
          onClick={(event) => {
            event.stopPropagation();
          }}
        >
          Apply
        </Button>
      </Link>
    </div>
  );
}

function TitleAndCompanyTopLevel({ posting }: PostingCardProps) {
  return (
    <div>
      <div className="artemis-h3">{posting.link_text}</div>
      <div className="mb-4 flex flex-row items-center gap-x-2 pt-2">
        <CompanyFavicon faviconKey={posting.company.favicon_external_key} />
        <div className="artemis-h4">{posting.company.name}</div>
      </div>
    </div>
  );
}

function PostingClosedBadge({
  last_closed_at,
}: {
  last_closed_at: string | null | undefined;
}) {
  return (
    <Badge className="gap-x-2 rounded-md border border-neutralGray-700 bg-neutralGray-800 p-2 text-neutralGray-400">
      <HeroIcon option={HeroIconOption.ArchiveBoxXMarkSolid} />
      <p className="artemis-body1 w-full text-nowrap">
        {`Job Closed ${last_closed_at || ""}`}
      </p>
    </Badge>
  );
}

function NewOrRepostedBadge({
  last_opened_at,
  last_closed_at,
}: {
  last_opened_at: string;
  last_closed_at: string | null | undefined;
}) {
  const closedMoreThanTwoWeeksBeforeOpened = last_closed_at
    ? areDatesMoreThanTwoWeeksApart(last_closed_at, last_opened_at)
    : false;

  if (closedMoreThanTwoWeeksBeforeOpened) {
    return (
      <Badge className="rounded-md border border-purple/30 bg-purple/20 text-purple">
        REPOSTED
      </Badge>
    );
  }

  if (isDateWithinThreeDays(last_opened_at)) {
    return (
      <Badge className="rounded-md border border-brand-500/30 bg-brand-500/20 text-brand-400">
        NEW
      </Badge>
    );
  }

  return null;
}

function PostingMetadata({ posting }: PostingCardProps) {
  const locationText = createLocationText(posting);
  return (
    <div className="container flex flex-col justify-between gap-y-1 p-0 md:flex-row md:items-end">
      <div className="flex w-full flex-col gap-y-1 md:flex-row">
        <div className="flex max-w-[400px] flex-1 flex-col gap-x-4 gap-y-1 p-0">
          {locationText && (
            <div className="flex flex-row items-center gap-x-2">
              <HeroIcon option={HeroIconOption.MapPin} isSelectable={false} />
              {locationText}
            </div>
          )}
          {posting.employment_type && (
            <div className="flex flex-row items-center gap-x-2">
              <HeroIcon
                option={HeroIconOption.Identification}
                isSelectable={false}
              />
              {posting.employment_type}
            </div>
          )}
        </div>
        <div className="flex flex-1 flex-col gap-x-4 gap-y-1 p-0 md:w-1/2">
          {posting.salary__minimum && (
            <div className="flex flex-row items-center gap-x-2">
              <HeroIcon
                option={HeroIconOption.Banknotes}
                isSelectable={false}
              />
              {formatSalary({ posting })}
            </div>
          )}
          {posting.years_of_experience && (
            <div className="flex flex-row items-center gap-x-2">
              <HeroIcon
                option={HeroIconOption.Briefcase}
                isSelectable={false}
              />
              {posting.years_of_experience}+ years
            </div>
          )}{" "}
        </div>
      </div>
      {posting.is_open ? (
        <div className="flex flex-row items-center gap-x-2 md:max-w-[200px] md:justify-end">
          <HeroIcon option={HeroIconOption.CalendarDays} isSelectable={false} />
          <div className="flex flex-row items-center gap-x-2">
            {reformatDate(posting.last_opened_at)}
            <NewOrRepostedBadge
              last_opened_at={posting.last_opened_at}
              last_closed_at={posting.last_closed_at}
            />
          </div>
        </div>
      ) : (
        <PostingClosedBadge
          last_closed_at={
            posting.last_closed_at ? reformatDate(posting.last_closed_at) : null
          }
        />
      )}
    </div>
  );
}

function determineIsSavedOrExcluded(
  isSaved: boolean | null | undefined,
  isExcluded: boolean | null | undefined,
) {
  if (isSaved) {
    return "saved";
  } else if (isExcluded) {
    return "excluded";
  } else {
    return null;
  }
}

function showPoof(selectedStatus: InteractionStatus, targetStatus: Status) {
  const case1 = selectedStatus === "all" && targetStatus === "excluded";
  const case2 = selectedStatus === "excluded" && targetStatus !== "excluded";
  const case3 = selectedStatus === "saved" && targetStatus !== "saved";

  return case1 || case2 || case3;
}

export interface InfiniteResponse {
  pages: (PostingResponse | undefined)[];
  pageParams: number[];
}

function mutatePosting(
  response: InfiniteResponse,
  posting: Posting,
  makeExcluded: boolean,
  makeSaved: boolean,
) {
  const pageParams = response.pageParams;
  const pages = response.pages.map((page) => {
    return {
      total: page?.total || 0,
      postings: (page?.postings
        .map((p) => {
          if (p && p.id === posting.id) {
            return {
              ...p,
              is_saved_posting: makeSaved,
              is_ignored_posting: makeExcluded,
            };
          }
          return p;
        })
        .filter((p): p is Posting => p !== undefined) || []) as Posting[],
    };
  });

  return {
    pages,
    pageParams,
  };
}

function removePosting(
  response: InfiniteResponse,
  posting: Posting,
): InfiniteResponse {
  const pageParams = response.pageParams;
  const pages = response.pages.map((page) => {
    return {
      total: page?.total || 0,
      postings:
        page?.postings
          .map((p) => {
            if (p && p.id === posting.id) {
              return undefined;
            }
            return p;
          })
          .filter((p): p is Posting => p !== undefined) || [],
    };
  });

  return {
    pages,
    pageParams,
  };
}

export default function PostingCard({
  posting,
  includeEmptyDiv,
  view,
}: PostingCardProps & {
  includeEmptyDiv: boolean;
  view: PostingView;
}) {
  const [isPoofing, setIsPoofing] = useState(false);
  const { status: selectedStatus } = usePostingView();
  const queryClient = useQueryClient();

  function handleStatusTransition(targetStatus: Status) {
    const currentStatus = determineIsSavedOrExcluded(
      posting.is_saved_posting,
      posting.is_ignored_posting,
    );

    queryClient.cancelQueries({
      queryKey: [infinitePostingsQueryKey],
    });

    queryClient.setQueriesData<InfiniteResponse>(
      { queryKey: [infinitePostingsQueryKey] },
      (old): InfiniteResponse | undefined => {
        if (!old) return undefined;

        // saved -> null on all
        // null -> saved on all
        if (
          (!targetStatus &&
            currentStatus === "saved" &&
            selectedStatus === "all") ||
          (targetStatus === "saved" && selectedStatus === "all")
        ) {
          return mutatePosting(old, posting, false, currentStatus !== "saved");
        } else if (
          // saved -> null on saved
          (!targetStatus &&
            currentStatus === "saved" &&
            selectedStatus === "saved") ||
          // excluded -> null on excluded
          (!targetStatus &&
            currentStatus === "excluded" &&
            selectedStatus === "excluded") ||
          // anything -> saved on excluded
          (targetStatus === "saved" && selectedStatus === "excluded") ||
          // anything -> excluded on non-excluded
          (targetStatus === "excluded" && selectedStatus !== "excluded")
        ) {
          return removePosting(old, posting);
        } else {
          throw new Error("Invalid state transition");
        }
      },
    );
  }

  const handleStatusClick = (targetStatus: Status) => {
    if (view === "list" && showPoof(selectedStatus, targetStatus)) {
      setIsPoofing(true);
      setTimeout(() => {
        handleStatusTransition(targetStatus);
      }, 500);
    } else {
      handleStatusTransition(targetStatus);
    }
  };

  useEffect(() => {
    setIsPoofing(false);
  }, [posting]);

  if (
    view === "list" &&
    showPoof(
      selectedStatus,
      determineIsSavedOrExcluded(
        posting.is_saved_posting,
        posting.is_ignored_posting,
      ),
    )
  ) {
    return null;
  }

  return (
    <>
      <div
        className={`container flex flex-col gap-y-2 rounded-lg border border-brand-700 bg-surface-50 p-5 shadow-card transition-all duration-200 hover:border-brand-600 hover:shadow-card-hover ${
          isPoofing && view === "list" ? "animate-poof" : ""
        }`}
        onAnimationEnd={() => {
          setIsPoofing(false);
        }}
      >
        <div className="container flex flex-col items-start justify-between p-0 md:flex-row">
          <TitleAndCompanyTopLevel posting={posting} />
          <InteractionButtons
            posting={posting}
            onStatusClick={handleStatusClick}
            status={determineIsSavedOrExcluded(
              posting.is_saved_posting,
              posting.is_ignored_posting,
            )}
            view={view}
          />
        </div>
        <PostingMetadata posting={posting} />
      </div>
      {includeEmptyDiv && <div className="h-2"></div>}
    </>
  );
}
