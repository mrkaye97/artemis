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
      ...props
    },
    ref,
  ) => {
    return (
      <div className="flex flex-col">
        {label && (
          <label
            className={cn(
              "artemis-body1 mb-1 text-gray-700",
              disabled && "border-opacity-50",
            )}
          >
            {label}
          </label>
        )}
        <div
          className={cn(
            "artemis-body1 flex h-10 w-full items-center rounded-2xl border border-gray-500 bg-white disabled:cursor-not-allowed disabled:opacity-50",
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
              "placeholder:artemis-body2 flex w-[100%] flex-1 rounded-md bg-white pl-2 pr-3 placeholder:text-gray-400 focus:outline-none disabled:opacity-50",
              error && "border-red",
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
