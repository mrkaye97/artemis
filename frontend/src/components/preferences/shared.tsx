import { Toggle } from "components/ui/toggle";
import { Skeleton } from "components/ui/skeleton";
import { ReactNode } from "react";
import { Button } from "components/ui/button";
import { EyeOff, Heart, X } from "lucide-react";
import { UserPreferenceStatusEnum } from "hooks/api/preferences";
import { cn } from "utils";

type PreferenceContainerProps = {
  sectionTitle: string;
  children: React.ReactNode;
  className?: string;
};

export function PreferenceContainer({
  sectionTitle,
  children,
  className,
}: PreferenceContainerProps) {
  return (
    <div className={"container flex flex-col gap-y-4 p-0 " + (className || "")}>
      <p className="artemis-body1">{sectionTitle}</p>
      {children}
    </div>
  );
}

export function PreferenceSkeleton({
  n,
  sectionTitle,
}: {
  n: number;
  sectionTitle: string;
}) {
  return (
    <PreferenceContainer sectionTitle={sectionTitle}>
      <div className="grid w-11/12 shrink-0 grid-cols-3 gap-2">
        {Array(n)
          .fill(0)
          .map((_, ix) => (
            <Skeleton key={ix} className="h-8 w-full rounded" />
          ))}
      </div>
    </PreferenceContainer>
  );
}

type PreferenceSelectorToggleProps = {
  label: string;
  handleChange: (isSelected: boolean) => void;
  pressed: boolean;
  disabled?: boolean | undefined;
};

export function PreferenceSelectorToggle({
  label,
  handleChange,
  pressed,
  disabled,
}: PreferenceSelectorToggleProps) {
  return (
    <Toggle
      disabled={disabled ?? false}
      pressed={pressed}
      onPressedChange={(event) => {
        handleChange(event.valueOf());
      }}
      className="border-surface-tertiary text-primary data-[state=on]:text-primary rounded-2xl border bg-transparent font-normal hover:bg-surface-brand-100 data-[state=on]:border-2 data-[state=on]:border-brand-primary data-[state=on]:bg-surface-brand-100 md:hover:bg-surface-brand-100"
    >
      {label}
    </Toggle>
  );
}

export function ToggleSelectorContainer({
  nColsOnLargeScreen = 3,
  children,
}: {
  nColsOnLargeScreen?: number;
  children: ReactNode;
}) {
  return (
    <div
      className={cn(
        "container",
        "flex",
        "flex-col",
        "gap-2",
        "p-0",
        "md:grid",
        "md:grid-cols-2",
        "lg:grid-cols-" + nColsOnLargeScreen.toString(),
      )}
    >
      {children}
    </div>
  );
}

type FavoriteExcludeAutocompleteOptionProps = {
  children: ReactNode;
  handleStatusChange: (
    status: UserPreferenceStatusEnum | null,
    action: "create" | "delete",
  ) => void;
  status: UserPreferenceStatusEnum | null;
  show: "icons" | "delete";
};

export function FavoriteExcludeAutocompleteOption({
  children,
  handleStatusChange,
  status,
  show,
}: FavoriteExcludeAutocompleteOptionProps) {
  return (
    <div className="container m-0 flex size-full flex-row justify-between rounded-full p-0">
      {show === "icons" && (
        <div className="ml-0 w-16 flex-initial">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => {
              const action = status === "EXCLUDED" ? "delete" : "create";

              handleStatusChange("EXCLUDED", action);
            }}
          >
            <EyeOff
              className={cn(
                "size-6",
                status === "EXCLUDED" ? "text-coral" : "text-content-secondary",
              )}
              fill={status === "EXCLUDED" ? "currentColor" : "none"}
            />
          </Button>
        </div>
      )}
      <div className="flex-1 content-center">{children}</div>
      {show === "icons" && (
        <div className="mr-1 flex-initial place-content-end items-end">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => {
              const action = status === "FAVORITED" ? "delete" : "create";

              handleStatusChange("FAVORITED", action);
            }}
          >
            <Heart
              className={cn(
                "size-6",
                status === "FAVORITED"
                  ? "text-accent-lime"
                  : "text-content-secondary",
              )}
              fill={status === "FAVORITED" ? "currentColor" : "none"}
            />
          </Button>
        </div>
      )}
      {show === "delete" && (
        <div className="mr-1 flex-initial content-center items-end justify-end">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => {
              handleStatusChange(status, "delete");
            }}
          >
            <X className="size-6" />
          </Button>
        </div>
      )}
    </div>
  );
}

export function NoStatuses({
  status,
  label,
}: {
  status: UserPreferenceStatusEnum;
  label: string;
}) {
  return (
    <p className="artemis-body2 text-content-secondary">{`No ${status.toLowerCase()} ${label.toLowerCase()}`}</p>
  );
}
