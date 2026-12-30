import type { ConfusionMatrixData } from "../types/api";

interface ConfusionMatrixTableProps {
  data: ConfusionMatrixData;
  title: string;
}

export function ConfusionMatrixTable({ data, title }: ConfusionMatrixTableProps) {
  const maxVal = Math.max(
    1,
    ...data.matrix.flatMap((row) => row)
  );

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
      <h3 className="text-sm font-semibold text-navy-800 mb-4">{title}</h3>
      <div className="overflow-x-auto">
        <table className="w-full text-xs border-collapse">
          <thead>
            <tr>
              <th className="p-2 text-left text-slate-500 font-medium border-b border-slate-200">
                Actual \ Predicted
              </th>
              {data.labels.map((label) => (
                <th
                  key={label}
                  className="p-2 text-center font-semibold text-navy-700 border-b border-slate-200"
                >
                  {label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.matrix.map((row, rowIdx) => (
              <tr key={data.labels[rowIdx]}>
                <td className="p-2 font-semibold text-navy-700 border-r border-slate-200 whitespace-nowrap">
                  {data.labels[rowIdx]}
                </td>
                {row.map((cell, colIdx) => {
                  const intensity = cell / maxVal;
                  const isDiagonal = rowIdx === colIdx;
                  const bg = isDiagonal
                    ? `rgba(22, 45, 87, ${0.15 + intensity * 0.75})`
                    : `rgba(225, 29, 72, ${cell > 0 ? 0.08 + intensity * 0.45 : 0.02})`;
                  const textColor =
                    isDiagonal && intensity > 0.45 ? "text-white" : "text-slate-800";

                  return (
                    <td
                      key={`${rowIdx}-${colIdx}`}
                      style={{ backgroundColor: bg }}
                      className={`p-3 text-center font-semibold border border-slate-100 rounded-sm ${textColor}`}
                    >
                      {cell}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
