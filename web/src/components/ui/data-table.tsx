import type { ReactNode } from "react";

interface DataTableProps {
  label: string;
  /** The first column holds the name of each row. The others are numbers, on the right. */
  head: readonly string[];
  rows: readonly { key: string; cells: readonly ReactNode[] }[];
}

export function DataTable({ label, head, rows }: DataTableProps) {
  return (
    <div
      tabIndex={0}
      role="region"
      aria-label={label}
      className="overflow-x-auto border-y border-line"
    >
      <table className="w-full text-[15px]">
        <thead className="text-sm text-quiet">
          <tr className="border-b border-line">
            {head.map((name, index) => (
              <th
                key={name}
                scope="col"
                className={`px-3 py-2 font-medium first:pl-0 last:pr-0 ${index ? "text-right" : "text-left"}`}
              >
                {name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {rows.map(({ key, cells: [name, ...numbers] }) => (
            <tr key={key}>
              <th scope="row" className="py-2 pr-3 text-left font-normal">
                {name}
              </th>
              {numbers.map((cell, index) => (
                <td
                  key={head[index + 1]}
                  className="px-3 py-2 text-right whitespace-nowrap tabular-nums last:pr-0"
                >
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
