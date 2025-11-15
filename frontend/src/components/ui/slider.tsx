import React, { useState } from "react";
import * as SliderPrimitive from "@radix-ui/react-slider";
import { cn } from "utils";

type SliderProps = {
  className?: string;
  min: number;
  max: number;
  minStepsBetweenThumbs: number;
  step: number;
  formatLabel?: (value: number) => string;
  value?: number[] | readonly number[];
  onValueChange?: (values: number[]) => void;
  disabled?: boolean | undefined;
};

const Slider = React.forwardRef(
  (
    {
      className,
      min,
      max,
      step,
      formatLabel,
      value,
      onValueChange,
      disabled,
      ...props
    }: SliderProps,
    ref,
  ) => {
    const initialValue = Array.isArray(value) ? value : [min, max];
    const [localValues, setLocalValues] = useState(initialValue);

    const handleValueChange = (newValues: number[]) => {
      setLocalValues(newValues);
      if (onValueChange) {
        onValueChange(newValues);
      }
    };

    return (
      <SliderPrimitive.Root
        ref={ref as React.RefObject<HTMLDivElement>}
        min={min}
        max={max}
        step={step}
        value={localValues}
        onValueChange={handleValueChange}
        className={cn(
          "relative mb-6 flex w-full touch-none select-none items-center",
          className,
        )}
        disabled={disabled ?? false}
        {...props}
        onPointerDown={(e) => {
          e.stopPropagation();
        }}
        onPointerUp={(e) => {
          e.stopPropagation();
        }}
      >
        <SliderPrimitive.Track
          className={cn(
            "relative",
            "h-1.5",
            "w-full",
            "grow",
            "overflow-hidden",
            "rounded-full",
            "bg-brand-primary/20",
            "hover:cursor-pointer",
            "data-[disabled]:cursor-auto",
          )}
        >
          <SliderPrimitive.Range className="absolute h-full bg-brand-primary data-[disabled]:opacity-50" />
        </SliderPrimitive.Track>
        {localValues.map((v, index) => (
          <React.Fragment key={index}>
            <div
              className="absolute text-center"
              style={{
                left: `calc(${((v - min) / (max - min)) * 100}% + 0px)`,
                top: `10px`,
              }}
            >
              <span className="artemis-body2">
                {formatLabel ? formatLabel(v) : value}
              </span>
            </div>
            <SliderPrimitive.Thumb className="block size-4 rounded-full border border-brand-primary bg-brand-primary shadow transition-colors hover:cursor-pointer focus-visible:outline-none focus-visible:ring-1 data-[disabled]:cursor-auto data-[disabled]:border-opacity-50 data-[disabled]:opacity-50" />
          </React.Fragment>
        ))}
      </SliderPrimitive.Root>
    );
  },
);

Slider.displayName = SliderPrimitive.Root.displayName;

export { Slider };
