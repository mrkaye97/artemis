import * as React from "react";
import * as TogglePrimitive from "@radix-ui/react-toggle";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "utils";

const toggleVariants = cva(
  "inline-flex items-center justify-start rounded-2xl artemis-body2 transition-colors hover:bg-muted hover:text-muted-foreground focus-visible:outline-none disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        contained:
          "border border-border-button-outlined text-primary bg-surface-button-pop disabled:bg-surface-disabled disabled:border-border-disabled disabled:text-content-disabled",
        outlined:
          "border border-border-button-outlined text-primary bg-surface-white disabled:bg-white disabled:border-border-disabled disabled:text-content-disabled",
        reverse:
          "border border-border-button-outlined text-content-reverse bg-surface-button-reverse disabled:bg-content-disabled disabled:border-border-disabled disabled:text-content-reverse",
        ghost: "bg-transparent",
      },
      size: {
        default: "h-[48px] px-3",
        sm: "h-9 px-2.5",
        lg: "h-11 px-5",
      },
    },
    defaultVariants: {
      variant: "outlined",
      size: "default",
    },
  },
);

const Toggle = React.forwardRef<
  React.ElementRef<typeof TogglePrimitive.Root>,
  React.ComponentPropsWithoutRef<typeof TogglePrimitive.Root> &
    VariantProps<typeof toggleVariants>
>(({ className, variant, size, ...props }, ref) => (
  <TogglePrimitive.Root
    ref={ref}
    className={cn(toggleVariants({ variant, size, className }))}
    {...props}
  />
));

Toggle.displayName = TogglePrimitive.Root.displayName;

export { Toggle, toggleVariants };
