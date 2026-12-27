import { YIELD } from "@/data/study";
import { formatSigned, formatWhole } from "@/lib/format";

const NUMBER = "px-3 py-2.5 text-right tabular-nums";
const HEAD = `${NUMBER} font-medium`;

export function AccuracyTable() {
  return (
    <div
      tabIndex={0}
      role="region"
      aria-label="Yield at twelve places"
      className="overflow-x-auto border-y border-line"
    >
      <table className="w-full text-[15px]">
        <thead className="text-sm text-quiet">
          <tr className="border-b border-line">
            <th scope="col" className="py-2.5 pr-3 text-left font-medium">
              Place
            </th>
            <th scope="col" className={HEAD}>
              SolarSight
            </th>
            <th scope="col" className={HEAD}>
              Global Solar Atlas
            </th>
            <th scope="col" className={`${HEAD} pr-0`}>
              Difference
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {YIELD.places.map((row) => (
            <tr key={row.place}>
              <th scope="row" className="py-2.5 pr-3 text-left font-normal">
                {row.place}
              </th>
              <td className={NUMBER}>{formatWhole(row.model_kwh_per_kw)}</td>
              <td className={NUMBER}>{formatWhole(row.atlas_kwh_per_kw)}</td>
              <td className={`${NUMBER} pr-0`}>{formatSigned(row.difference_percent)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
