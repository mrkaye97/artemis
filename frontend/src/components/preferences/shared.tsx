import { Toggle } from "components/ui/toggle";
import { Skeleton } from "components/ui/skeleton";
import { ReactNode, useState } from "react";
import { Checkbox } from "components/ui/checkbox";
import { Button } from "components/ui/button";
import { EyeOff, Heart, X } from "lucide-react";
import { UserPreferenceStatusEnum } from "hooks/api/preferences";
import { ToggleGroup, ToggleGroupItem } from "components/ui/toggle-group";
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
  key: string | number;
  label: string;
  handleChange: (isSelected: boolean) => void;
  pressed: boolean;
  disabled?: boolean | undefined;
};

export function PreferenceSelectorToggle({
  key,
  label,
  handleChange,
  pressed,
  disabled,
}: PreferenceSelectorToggleProps) {
  return (
    <Toggle
      key={key}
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

type CheckboxWithTextProps = {
  text: string;
  handleChange: (isSelected: boolean) => void;
  isChecked: boolean;
};

export function CheckboxWithText({
  text,
  handleChange,
  isChecked,
}: CheckboxWithTextProps) {
  return (
    <div className="m-0 flex flex-row items-center gap-x-2 p-0">
      <Checkbox
        checked={isChecked}
        onCheckedChange={(checked) => {
          if (typeof checked !== "boolean") return;

          handleChange(checked);
        }}
      />
      <p>{text}</p>
    </div>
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
    <div className="border-surface-tertiary rounded-xl border bg-surface-secondary p-4 md:w-[440px]">
      <p className="artemis-body2 text-center text-content-secondary">{`You don't have any ${status.toLowerCase()} ${label.toLowerCase()}`}</p>
    </div>
  );
}

type ToggleGroupExampleProps<T> = {
  options: T[];
  defaultSelection: T;
  onValueChange: (value: T) => void;
  disabled?: boolean;
};

export function ToggleOptionButtons<T extends string>({
  options,
  defaultSelection,
  onValueChange,
  disabled,
}: ToggleGroupExampleProps<T>) {
  const [selected, setSelected] = useState<T>(defaultSelection);

  return (
    <ToggleGroup
      type="single"
      value={selected}
      onValueChange={(value) => {
        setSelected(value as T);
        onValueChange(value as T);
      }}
      className="flex gap-x-0"
      disabled={disabled || false}
    >
      {options.map((option, index) => (
        <ToggleGroupItem
          key={option}
          value={option}
          className={cn([
            "px-4",
            "py-2",
            "h-full",
            selected === option
              ? "border-2 border-brand-primary bg-surface-brand-100"
              : "border border-gray-500 bg-white text-black",
            index === 0
              ? "rounded-l-lg rounded-r-none"
              : index === options.length - 1
                ? "rounded-l-none rounded-r-lg"
                : "",
          ])}
        >
          {option}
        </ToggleGroupItem>
      ))}
    </ToggleGroup>
  );
}
