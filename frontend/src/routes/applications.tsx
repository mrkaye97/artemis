import { useApplications } from "@/hooks/api/applications";
import { createFileRoute, Link } from "@tanstack/react-router";
import { components } from "types/schema";
import { reformatDate } from "common/dates/dateMunging";
import {
  useReactTable,
  getCoreRowModel,
  getPaginationRowModel,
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
type OrderByColumn = "created_at" | "updated_at" | "company" | "status";
type OrderByDirection = "asc" | "desc";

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
    ApplicationStatus[] | undefined
  >();
  const [orderByColumn, setOrderByColumn] = useState<
    OrderByColumn | undefined
  >();
  const [orderByDirection, setOrderByDirection] = useState<
    OrderByDirection | undefined
  >();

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
        header: "Job Title",
        cell: (info) => (
          <Link
            to="/postings/$posting"
            params={{ posting: info.row.original.application.posting_id }}
            className="text-brand-300 hover:text-brand-200 hover:underline"
          >
            {info.getValue() as string}
          </Link>
        ),
      },
      {
        accessorFn: (row) => row.posting.company.name,
        id: "company",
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
        cell: (info) => info.getValue(),
      },
      {
        accessorFn: (row) => row.application.status,
        id: "status",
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

          return (
            <Select
              value={currentStatus}
              onValueChange={(newStatus: ApplicationStatus) => {
                createMutation.mutate({
                  body: {
                    posting_id: postingId,
                    status: newStatus,
                  },
                  headers: createAuthHeader(),
                });
              }}
            >
              <SelectTrigger className="w-[180px]">
                <SelectValue />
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
    [createMutation, handleSort],
  );

  const table = useReactTable({
    data: applications.data ?? [],
    columns,
    getCoreRowModel: getCoreRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    onPaginationChange: setPagination,
    state: {
      pagination,
    },
  });

  return (
    <div className="flex h-full w-full flex-col gap-4">
      <div className="flex items-center justify-between">
        <h1 className="artemis-h2 text-brand-300">Applications</h1>

        <Select
          value={statusFilter?.[0] || "all"}
          onValueChange={(value) => {
            if (value === "all") {
              setStatusFilter(undefined);
            } else {
              setStatusFilter([value as ApplicationStatus]);
            }
          }}
        >
          <SelectTrigger className="w-[200px]">
            <SelectValue placeholder="Filter by status" />
          </SelectTrigger>
          <SelectContent>
            <SelectGroup>
              <SelectItem value="all">All Statuses</SelectItem>
              {APPLICATION_STATUSES.map((status) => (
                <SelectItem key={status} value={status}>
                  {status}
                </SelectItem>
              ))}
            </SelectGroup>
          </SelectContent>
        </Select>
      </div>

      <div className="rounded-lg border border-brand-700 bg-surface-50 shadow-card">
        <Table>
          <TableHeader className="border-b border-brand-700 bg-brand-800">
            {table.getHeaderGroups().map((headerGroup) => (
              <TableRow
                key={headerGroup.id}
                className="border-brand-700 hover:bg-brand-800"
              >
                {headerGroup.headers.map((header) => (
                  <TableHead
                    key={header.id}
                    className="artemis-body1 font-semibold text-brand-300"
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
                      className="artemis-body2 text-brand-300"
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
