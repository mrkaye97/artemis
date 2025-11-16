import { Skeleton } from "components/ui/skeleton";

export default function PostingCardSkeleton() {
  return (
    <div className="container flex flex-col gap-y-2 rounded-lg border border-brand-700 bg-surface-50 p-5 shadow-card">
      <div className="container flex flex-col items-start justify-between gap-4 p-0 md:flex-row">
        <div className="flex-1">
          <Skeleton className="mb-2 h-6 w-3/4" />
          <div className="mb-4 flex flex-row items-center gap-x-2 pt-2">
            <Skeleton className="size-8 rounded" />
            <Skeleton className="h-6 w-32" />
          </div>
        </div>
        <div className="flex flex-row items-center gap-x-2">
          <Skeleton className="h-10 w-10" />
          <Skeleton className="h-10 w-10" />
          <Skeleton className="h-10 w-20" />
        </div>
      </div>
      <div className="container flex flex-col justify-between gap-y-1 p-0 md:flex-row md:items-end">
        <div className="flex w-full flex-col gap-y-1 md:flex-row">
          <div className="flex max-w-[400px] flex-1 flex-col gap-x-4 gap-y-1 p-0">
            <Skeleton className="h-6 w-40" />
            <Skeleton className="h-6 w-32" />
          </div>
          <div className="flex flex-1 flex-col gap-x-4 gap-y-1 p-0 md:w-1/2">
            <Skeleton className="h-6 w-24" />
            <Skeleton className="h-6 w-28" />
          </div>
        </div>
        <div className="flex flex-row items-center gap-x-2 md:max-w-[200px] md:justify-end">
          <Skeleton className="h-6 w-24" />
        </div>
      </div>
    </div>
  );
}
