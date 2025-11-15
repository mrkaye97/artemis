"use client";

import { ChevronsUpDown } from "lucide-react";

import { Button } from "./button";
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandList,
} from "./command";
import { Popover, PopoverContent, PopoverTrigger } from "./popover";
import { ReactNode, useCallback, useState } from "react";
import { Label } from "./label";

export type AutocompleteOption = {
  value: string;
  label: string;
};

export type AutocompleteProps = {
  options: AutocompleteOption[];
  selectedOptions: AutocompleteOption[];
  dropdownLabel: string;
  handleRenderOption: (option: AutocompleteOption) => ReactNode;
  handleSelect: (option: AutocompleteOption) => void;
  handleUnselect: (option: AutocompleteOption) => void;
  disabled?: boolean;
  triggerLabelText?: string;
};

const MAX_ITEMS_TO_DISPLAY = 5;

export function Autocomplete({
  options,
  selectedOptions,
  dropdownLabel,
  handleRenderOption,
  handleSelect,
  handleUnselect,
  disabled = false,
  triggerLabelText,
}: AutocompleteProps) {
  const [inputValue, setInputValue] = useState("");

  const hiddenOptionsCount = selectedOptions.length - MAX_ITEMS_TO_DISPLAY;

  const handleSelectCallback = useCallback(
    (option: AutocompleteOption) => {
      setInputValue("");

      if (selectedOptions.find((o) => o.value === option.value)) {
        handleUnselect(option);
      } else {
        handleSelect(option);
      }
    },
    [handleSelect, handleUnselect, selectedOptions],
  );

  return (
    <Popover>
      <PopoverTrigger asChild disabled={disabled}>
        <div className="min-h-12 w-[300px]">
          <Button
            id="trigger"
            data-selected={selectedOptions.length > 0}
            variant="outlined"
            role="combobox"
            className="min-h-12 w-full px-4 text-content-primary hover:border-2 hover:border-border-input-selected data-[selected=true]:border-2 data-[selected=true]:border-border-input-selected data-[selected=true]:bg-surface-brand-100"
          >
            <div className="flex flex-row items-center gap-x-1 gap-y-2">
              <p className="artemis-body2 pr-1">{dropdownLabel}:</p>
              {selectedOptions.length > 0 && (
                <div className="my-1 flex flex-wrap items-center gap-x-1 gap-y-2">
                  {selectedOptions
                    .slice(0, MAX_ITEMS_TO_DISPLAY)
                    .map((option, index) => (
                      <p className="artemis-subtitle2">
                        {`${option.label}${index < selectedOptions.length - 1 ? "," : ""}`}
                      </p>
                    ))}
                  {hiddenOptionsCount > 0 && (
                    <span className="text-muted-foreground">
                      +{hiddenOptionsCount} more...
                    </span>
                  )}
                </div>
              )}
            </div>

            <div className="ml-auto">
              <ChevronsUpDown className="h-4 w-4 shrink-0 opacity-50" />
            </div>
          </Button>
          {triggerLabelText && (
            <Label htmlFor="trigger">
              <p className="pl-4 pt-1 text-xs">{triggerLabelText}</p>
            </Label>
          )}
        </div>
      </PopoverTrigger>
      <PopoverContent className="w-[300px] p-0">
        <Command shouldFilter={false}>
          <CommandInput
            placeholder={`Search ${dropdownLabel}...`}
            value={inputValue}
            onChangeCapture={(e) => setInputValue(e.currentTarget.value)}
          />
          <CommandList>
            {options.length === 0 && (
              <CommandEmpty>{`No ${dropdownLabel} found`}</CommandEmpty>
            )}
            <CommandGroup>
              {options
                .filter((o) =>
                  o.label.toLowerCase().includes(inputValue.toLowerCase()),
                )
                .map((option) => (
                  <div
                    key={option.value}
                    className="hover:cursor-pointer hover:bg-gray-100"
                    onClick={() => handleSelectCallback(option)}
                  >
                    {handleRenderOption(option)}
                  </div>
                ))}
            </CommandGroup>
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  );
}
