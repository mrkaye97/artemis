import { cn } from "utils";

function Skeleton({
  className,
  ...props
}: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "animate-pulse rounded-md bg-gray-500 opacity-30",
        className,
      )}
      {...props}
    />
  );
}

export { Skeleton };
