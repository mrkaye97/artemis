import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center whitespace-nowrap transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-400 focus-visible:ring-offset-2 focus-visible:ring-offset-neutralGray-950 disabled:pointer-events-none disabled:opacity-50 px-6 py-2.5 rounded-lg font-medium text-sm hover:cursor-pointer gap-x-2",
  {
    variants: {
      variant: {
        contained:
          "text-brand-900 bg-accent-lime hover:bg-accent-sage active:bg-accent-mint shadow-md shadow-accent-lime/10 hover:shadow-accent-lime/20 disabled:bg-brand-700 disabled:text-brand-500 disabled:shadow-none",
        outlined:
          "border border-brand-600 text-accent-cream bg-transparent hover:bg-brand-800 hover:border-brand-500 active:bg-brand-700 disabled:bg-transparent disabled:border-brand-700 disabled:text-brand-600",
        reverse:
          "border border-neutralGray-700 text-neutralGray-950 bg-neutralGray-50 hover:bg-white disabled:bg-neutralGray-700 disabled:text-neutralGray-600",
        ghost:
          "bg-transparent hover:bg-neutralGray-800 text-neutralGray-300 hover:text-neutralGray-100",
        destructive:
          "text-white bg-red hover:bg-red-600 shadow-lg shadow-red/20 hover:shadow-red/30",
      },
      size: {
        default: "h-10",
        large: "h-12 text-base px-8",
        icon: "size-10 px-0",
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
