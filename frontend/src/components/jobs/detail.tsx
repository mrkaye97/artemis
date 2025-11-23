import { components } from "types/schema";
import { ExternalLink, Heart, EyeOff } from "lucide-react";
import { Button } from "components/ui/button";
import PostingCard, { CompanyFavicon } from "./postingCard";
import {
  useCompanyPreferences,
  UserPreferenceStatusEnum,
} from "hooks/api/preferences";
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "@tanstack/react-router";
import DOMPurify from "dompurify";
import { useAuth } from "hooks/auth/auth";

type Posting = components["schemas"]["PostingWithCompany"];

type PostingProp = { posting: Posting };

type DetailViewProps = PostingProp;

export function CompanyMetadataLine({
  value,
  icon: Icon,
  href,
}: {
  value: string | number | null | undefined;
  href?: string;
  icon: React.ComponentType<{ className?: string }>;
}) {
  return (
    value && (
      <div className="container flex flex-row items-center gap-x-2 px-0 py-1">
        <Icon className="size-6" />
        {href ? (
          <a
            href={href}
            target={"_blank"}
            rel="noopener noreferrer"
            style={{
              textDecoration: "underline",
            }}
          >
            <p>{value}</p>
          </a>
        ) : (
          <p>{value}</p>
        )}
      </div>
    )
  );
}

type CompanyPreferenceButtonsProps = Pick<
  PostingProp["posting"]["company"],
  "id" | "name"
>;

export function CompanyPreferenceButtons({
  id,
  name,
}: CompanyPreferenceButtonsProps) {
  const [status, setStatus] = useState<UserPreferenceStatusEnum | null>(null);
  const navigate = useNavigate();
  const { createAuthHeader, isAuthenticated } = useAuth();

  const {
    data: _companyPreferences,
    isLoading,
    deleteMutation,
    createMutation,
  } = useCompanyPreferences();

  const companyPreferences = useMemo(
    () => _companyPreferences || [],
    [_companyPreferences],
  );

  useEffect(() => {
    if (isLoading) return;

    setStatus(
      companyPreferences.find((p) => p.company_id === id)?.status || null,
    );
  }, [isLoading, id, companyPreferences]);

  async function handleChange({
    currentStatus,
    targetStatus,
  }: {
    currentStatus: UserPreferenceStatusEnum | null;
    targetStatus: UserPreferenceStatusEnum;
  }) {
    if (currentStatus !== targetStatus) {
      setStatus(targetStatus);
      await createMutation.mutateAsync({
        body: {
          company_id: id,
          status: targetStatus,
        },
        headers: createAuthHeader(),
      });
    } else {
      setStatus(null);
      await deleteMutation.mutateAsync({
        params: {
          query: {
            company_id: id,
          },
        },
        headers: createAuthHeader(),
      });
    }
  }

  return (
    <div className="container flex w-full flex-col gap-y-2 p-0">
      <Button
        variant="outlined"
        onClick={async () =>
          handleChange({
            currentStatus: status,
            targetStatus: "FAVORITED",
          })
        }
        disabled={!isAuthenticated}
      >
        {status === "FAVORITED" ? (
          <Heart className="size-6 text-accent-lime" fill="currentColor" />
        ) : (
          <Heart className="size-6 text-content-secondary" />
        )}
        {status === "FAVORITED" ? "Un-favorite " + name : "Favorite " + name}
      </Button>
      <Button
        variant="outlined"
        onClick={async () =>
          handleChange({
            currentStatus: status,
            targetStatus: "EXCLUDED",
          })
        }
        disabled={!isAuthenticated}
      >
        <EyeOff
          className={
            status === "EXCLUDED"
              ? "text-coral size-6"
              : "size-6 text-content-secondary"
          }
          fill={status === "EXCLUDED" ? "currentColor" : "none"}
        />
        {status === "EXCLUDED" ? "Un-exclude " + name : "Exclude " + name}
      </Button>
      <Button
        variant="outlined"
        onClick={() => {
          navigate({ to: "/companies/$company/jobs", params: { company: id } });
        }}
      >
        View all jobs at {name}
      </Button>
    </div>
  );
}

function CompanyDetailPane({ posting }: PostingProp) {
  return (
    <div className="container w-full flex-1 flex-col rounded-lg border border-brand-700 bg-surface-50 p-4 shadow-card md:flex md:max-w-[33%] md:px-8">
      <div className="mb-4 flex flex-row items-center gap-x-2 pt-2">
        <CompanyFavicon faviconKey={posting.company.favicon_external_key} />
        <div className="artemis-h4">{posting.company.name}</div>
      </div>
      <CompanyMetadataLine
        href={posting.company.site_url}
        value={posting.company.site_url
          .replace("http://", "")
          .replace("https://", "")}
        icon={ExternalLink}
      />
      {posting.company.description && (
        <div className="overflow-y-auto pt-4">
          <p className="artemis-emphasis1">Overview</p>
          <p className="artemis-body1">{posting.company.description}</p>
        </div>
      )}
      <div className="mt-4 gap-y-4 overflow-y-auto">
        <p className="artemis-emphasis1 mb-2">Actions</p>
        <CompanyPreferenceButtons
          id={posting.company.id}
          name={posting.company.name}
        />
      </div>
    </div>
  );
}

function DetailPanes({ posting }: PostingProp) {
  return (
    <div className="mt-1 flex w-full flex-col gap-2 py-2 md:flex-row md:px-0 xl:m-auto">
      {posting.content__html && (
        <div className="flex flex-[2] flex-col gap-y-8 overflow-y-auto rounded-lg border border-brand-700 bg-surface-50 px-4 py-6 shadow-card md:max-w-[66%] md:px-8">
          <div
            dangerouslySetInnerHTML={{
              __html: DOMPurify.sanitize(posting.content__html),
            }}
            className="posting-content-html"
          />
        </div>
      )}
      <CompanyDetailPane posting={posting} />
    </div>
  );
}

export default function DetailView({ posting }: DetailViewProps) {
  return (
    <div className="container flex w-full flex-col items-center justify-center px-0 py-4 md:px-0">
      <div className="w-full px-0 md:flex-row">
        <PostingCard posting={posting} view="detail" />
      </div>
      <DetailPanes posting={posting} />
    </div>
  );
}
