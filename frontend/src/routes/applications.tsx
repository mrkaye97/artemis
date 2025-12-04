import { useApplications } from "@/hooks/api/applications";
import { createFileRoute, Link } from "@tanstack/react-router";
import { components } from "types/schema";
import { reformatDate } from "common/dates/dateMunging";
import {
  useReactTable,
  getCoreRowModel,
  ColumnDef,
  flexRender,
} from "@tanstack/react-table";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { useCallback, useMemo, useState } from "react";
import { ArrowUpDown } from "lucide-react";
import { useAuth } from "@/hooks/auth/auth";

export const Route = createFileRoute("/applications")({
  component: Applications,
});

type ApplicationPostingTuple = components["schemas"]["ApplicationPostingTuple"];
type ApplicationStatus = components["schemas"]["ApplicationStatus"];
export type OrderByColumn = components["schemas"]["OrderByColumn"];
export type OrderByDirection = components["schemas"]["OrderByDirection"];

const APPLICATION_STATUSES: ApplicationStatus[] = [
  "Excluded",
  "Saved",
  "Applied",
  "Interviewing",
  "Ghosted",
  "Rejected",
  "Offer Received",
  "Offer Accepted",
  "Offer Declined",
  "Withdrew",
];

function Applications() {
  const [pagination, setPagination] = useState({
    pageIndex: 0,
    pageSize: 10,
  });
  const [statusFilter, setStatusFilter] = useState<
    ApplicationStatus | null | undefined
  >();
  const [orderByColumn, setOrderByColumn] = useState<
    OrderByColumn | undefined
  >();
  const [orderByDirection, setOrderByDirection] = useState<
    OrderByDirection | undefined
  >();
  const [updatingPostingId, setUpdatingPostingId] = useState<string | null>(
    null,
  );

  const { applications, createMutation } = useApplications({
    statusFilter,
    orderByColumn,
    orderByDirection,
  });
  const { createAuthHeader } = useAuth();

  const handleSort = useCallback(
    (column: OrderByColumn) => {
      if (orderByColumn === column) {
        if (orderByDirection === "asc") {
          setOrderByDirection("desc");
        } else {
          setOrderByColumn(undefined);
          setOrderByDirection(undefined);
        }
      } else {
        setOrderByColumn(column);
        setOrderByDirection("asc");
      }
    },
    [orderByColumn, orderByDirection],
  );

  const columns = useMemo<ColumnDef<ApplicationPostingTuple>[]>(
    () => [
      {
        accessorFn: (row) => row.posting.link_text,
        id: "job_title",
        size: 400,
        header: () => {
          return (
            <Button
              variant="ghost"
              onClick={() => handleSort("job_title")}
              className="px-0 hover:bg-transparent"
            >
              Job Title
              <ArrowUpDown className="ml-2 size-4" />
            </Button>
          );
        },
        cell: (info) => (
          <Link
            to="/postings/$posting"
            params={{ posting: info.row.original.application.posting_id }}
            className="text-content-primary hover:text-brand-100 hover:underline"
          >
            {info.getValue() as string}
          </Link>
        ),
      },
      {
        accessorFn: (row) => row.posting.company.name,
        id: "company",
        size: 200,
        header: () => {
          return (
            <Button
              variant="ghost"
              onClick={() => handleSort("company")}
              className="px-0 hover:bg-transparent"
            >
              Company
              <ArrowUpDown className="ml-2 size-4" />
            </Button>
          );
        },
        cell: (info) => {
          const val = info.getValue() as string;

          return (
            <a
              href={info.row.original.posting.company.site_url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-content-primary hover:text-brand-100 hover:underline"
            >
              <span>{val}</span>
            </a>
          );
        },
      },
      {
        accessorFn: (row) => row.application.status,
        id: "status",
        size: 200,
        header: () => {
          return (
            <Button
              variant="ghost"
              onClick={() => handleSort("status")}
              className="px-0 hover:bg-transparent"
            >
              Status
              <ArrowUpDown className="ml-2 size-4" />
            </Button>
          );
        },
        cell: (info) => {
          const currentStatus = info.getValue() as ApplicationStatus;
          const postingId = info.row.original.application.posting_id;
          const isUpdating = updatingPostingId === postingId;

          return (
            <Select
              value={currentStatus}
              disabled={isUpdating}
              onValueChange={(newStatus: ApplicationStatus) => {
                setUpdatingPostingId(postingId);
                createMutation.mutate(
                  {
                    body: {
                      posting_id: postingId,
                      status: newStatus,
                    },
                    headers: createAuthHeader(),
                  },
                  {
                    onSettled: () => {
                      setUpdatingPostingId(null);
                    },
                  },
                );
              }}
            >
              <SelectTrigger className="w-[180px]">
                {isUpdating ? (
                  <div className="flex items-center gap-2">
                    <div className="size-4 animate-spin rounded-full border-2 border-brand-600 border-t-brand-300" />
                    <SelectValue />
                  </div>
                ) : (
                  <SelectValue />
                )}
              </SelectTrigger>
              <SelectContent>
                <SelectGroup>
                  {APPLICATION_STATUSES.map((status) => (
                    <SelectItem key={status} value={status}>
                      {status}
                    </SelectItem>
                  ))}
                </SelectGroup>
              </SelectContent>
            </Select>
          );
        },
      },
      {
        accessorFn: (row) => row.application.created_at,
        id: "created_at",
        size: 150,
        header: () => {
          return (
            <Button
              variant="ghost"
              onClick={() => handleSort("created_at")}
              className="px-0 hover:bg-transparent"
            >
              Saved At
              <ArrowUpDown className="ml-2 size-4" />
            </Button>
          );
        },
        cell: (info) => reformatDate(info.getValue() as string),
      },
      {
        accessorFn: (row) => row.application.updated_at,
        id: "updated_at",
        size: 150,
        header: () => {
          return (
            <Button
              variant="ghost"
              onClick={() => handleSort("updated_at")}
              className="px-0 hover:bg-transparent"
            >
              Last Updated
              <ArrowUpDown className="ml-2 size-4" />
            </Button>
          );
        },
        cell: (info) => reformatDate(info.getValue() as string),
      },
    ],
    [handleSort, createMutation, createAuthHeader, updatingPostingId],
  );

  const paginatedData = useMemo(() => {
    const allData = applications.data ?? [];
    const start = pagination.pageIndex * pagination.pageSize;
    const end = start + pagination.pageSize;
    return allData.slice(start, end);
  }, [applications.data, pagination.pageIndex, pagination.pageSize]);

  const table = useReactTable({
    data: paginatedData,
    columns,
    getCoreRowModel: getCoreRowModel(),
    onPaginationChange: setPagination,
    state: {
      pagination,
    },
    manualPagination: true,
    pageCount: Math.ceil(
      (applications.data?.length ?? 0) / pagination.pageSize,
    ),
  });

  return (
    <div className="flex h-full w-full flex-col">
      <div className="flex w-full flex-col items-start justify-between gap-2 border-b border-brand-600/30 bg-brand-900 pb-4 lg:flex-row lg:items-end">
        <p className="text-lg font-medium text-content-primary lg:text-xl lg:font-semibold">
          Applications
        </p>

        <Select
          value={statusFilter || "all"}
          onValueChange={(value) => {
            if (value === "all") {
              setStatusFilter(undefined);
            } else {
              setStatusFilter(value as ApplicationStatus);
            }
          }}
        >
          <SelectTrigger
            label="Status"
            className="flex h-12 w-full min-w-[200px] lg:w-[260px]"
          >
            <SelectValue placeholder={statusFilter || "All"} />
          </SelectTrigger>
          <SelectContent>
            <SelectGroup>
              <SelectItem value="all">All</SelectItem>
              {APPLICATION_STATUSES.map((status) => (
                <SelectItem key={status} value={status}>
                  {status}
                </SelectItem>
              ))}
            </SelectGroup>
          </SelectContent>
        </Select>
      </div>

      <div className="mt-4 flex max-h-[calc(100vh-200px)] flex-col overflow-hidden rounded-lg border border-brand-700 bg-surface-50 p-4 shadow-card">
        <div className="flex-1 overflow-auto">
          <Table>
            <TableHeader className="sticky top-0 z-10 border-b border-brand-700 bg-brand-800">
              {table.getHeaderGroups().map((headerGroup) => (
                <TableRow
                  key={headerGroup.id}
                  className="border-brand-700 hover:bg-brand-800"
                >
                  {headerGroup.headers.map((header) => (
                    <TableHead
                      key={header.id}
                      className="artemis-body1 font-semibold text-brand-200"
                      style={{ width: header.column.getSize() }}
                    >
                      {header.isPlaceholder
                        ? null
                        : flexRender(
                            header.column.columnDef.header,
                            header.getContext(),
                          )}
                    </TableHead>
                  ))}
                </TableRow>
              ))}
            </TableHeader>
            <TableBody>
              {applications.isLoading ? (
                <TableRow className="hover:bg-transparent">
                  <TableCell
                    colSpan={columns.length}
                    className="py-12 text-center"
                  >
                    <div className="flex items-center justify-center">
                      <div className="size-8 animate-spin rounded-full border-4 border-brand-600 border-t-brand-300" />
                    </div>
                  </TableCell>
                </TableRow>
              ) : !applications.data || applications.data.length === 0 ? (
                <TableRow className="hover:bg-transparent">
                  <TableCell
                    colSpan={columns.length}
                    className="py-12 text-center"
                  >
                    <div className="flex flex-col items-center gap-2">
                      <p className="artemis-h4 text-brand-300">
                        No applications yet
                      </p>
                      <p className="artemis-body2 text-brand-500">
                        Save or exclude job postings to track your applications
                      </p>
                    </div>
                  </TableCell>
                </TableRow>
              ) : (
                table.getRowModel().rows.map((row) => (
                  <TableRow
                    key={row.id}
                    className="border-brand-700 hover:bg-brand-800"
                  >
                    {row.getVisibleCells().map((cell) => (
                      <TableCell
                        key={cell.id}
                        className="artemis-body2 text-brand-200"
                        style={{ width: cell.column.getSize() }}
                      >
                        {flexRender(
                          cell.column.columnDef.cell,
                          cell.getContext(),
                        )}
                      </TableCell>
                    ))}
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </div>

        <div className="flex items-center justify-between border-t border-brand-700 px-4 py-3">
          <div className="artemis-body2 text-brand-400">
            Page {table.getState().pagination.pageIndex + 1} of{" "}
            {table.getPageCount()}
          </div>
          <div className="flex gap-2">
            <Button
              variant="outlined"
              onClick={() => table.previousPage()}
              disabled={!table.getCanPreviousPage()}
            >
              Previous
            </Button>
            <Button
              variant="outlined"
              onClick={() => table.nextPage()}
              disabled={!table.getCanNextPage()}
            >
              Next
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
