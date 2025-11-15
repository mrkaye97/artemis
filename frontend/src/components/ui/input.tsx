import * as React from "react";

import { cn } from "utils";

export interface InputProps
  extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  helperText?: string;
  startAdornment?: React.ReactNode;
  endAdornment?: React.ReactNode;
  disabled?: boolean;
  error?: boolean;
  inputClassName?: string;
}

const Input = React.forwardRef<HTMLInputElement, InputProps>(
  (
    {
      className,
      type,
      label,
      helperText,
      startAdornment,
      endAdornment,
      disabled,
      error,
      inputClassName,
      ...props
    },
    ref,
  ) => {
    return (
      <div className="flex flex-col">
        {label && (
          <label
            className={cn(
              "artemis-body1 mb-1 text-content-secondary",
              disabled && "border-opacity-50",
            )}
          >
            {label}
          </label>
        )}
        <div
          className={cn(
            "artemis-body1 flex h-10 w-full items-center rounded-lg border border-brand-600 bg-brand-800 text-content-primary disabled:cursor-not-allowed disabled:opacity-50",
            className,
          )}
        >
          {startAdornment && (
            <span className="text-muted-foreground artemis-body1">
              {startAdornment}
            </span>
          )}
          <input
            type={type}
            disabled={disabled}
            className={cn(
              "artemis-body1 flex w-[100%] flex-1 rounded-md bg-transparent pl-2 pr-3 placeholder:text-neutralGray-500 focus:outline-none disabled:opacity-50",
              error && "border-red",
              inputClassName,
            )}
            ref={ref}
            {...props}
          />
          {endAdornment && (
            <span className="text-muted-foreground artemis-body1 px-3">
              {endAdornment}
            </span>
          )}
        </div>
        {helperText && (
          <span className="text-muted-foreground mt-1 text-xs">
            {helperText}
          </span>
        )}
      </div>
    );
  },
);

Input.displayName = "Input";

export { Input };
