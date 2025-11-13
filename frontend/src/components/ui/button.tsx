import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center whitespace-nowrap transition-colors focus-visible:outline-none disabled:pointer-events-none disabled:opacity-50 px-8 py-2 rounded-2xl font-semibold text-base hover:cursor-pointer gap-x-2",
  // TODO:  hover:shadow-button-shadow
  {
    variants: {
      variant: {
        contained:
          "border border-border-button-outlined text-primary bg-surface-button-pop disabled:bg-surface-disabled disabled:border-border-disabled disabled:text-content-disabled",
        outlined:
          "border border-border-button-outlined text-content-brand bg-surface-white disabled:bg-white disabled:border-border-disabled disabled:text-content-disabled",
        reverse:
          "border border-border-button-outlined text-content-reverse bg-surface-button-reverse disabled:bg-content-disabled disabled:border-border-disabled disabled:text-content-reverse",
        ghost: "bg-transparent",
        destructive: "border-none text-white bg-red",
      },
      size: {
        default: "h-12",
        large: "h-14",
        icon: "size-12 px-0",
      },
    },
    defaultVariants: {
      variant: "contained",
    },
  },
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : "button";
    return (
      <Comp
        className={cn(buttonVariants({ variant, size, className }))}
        ref={ref}
        {...props}
      />
    );
  },
);
Button.displayName = "Button";

export { Button, buttonVariants };
