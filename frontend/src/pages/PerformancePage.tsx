import { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ConfusionMatrixTable } from "../components/ConfusionMatrixTable";
import { MetricCard } from "../components/MetricCard";
import type { ModelInfoResponse } from "../types/api";

interface PerformancePageProps {
  modelInfo: ModelInfoResponse | null;
  loading: boolean;
  error: string | null;
}

export function PerformancePage({
  modelInfo,
  loading,
  error,
}: PerformancePageProps) {
  const [selectedTarget, setSelectedTarget] = useState<"priority" | "routing_queue">(
    "priority"
  );

  if (loading && !modelInfo) {
    return (
      <div className="p-8 text-sm text-slate-500">
        Loading model evaluation metrics...
      </div>
    );
  }

  if (error && !modelInfo) {
    return (
      <div className="p-6 bg-rose-50 border border-rose-200 rounded-xl text-rose-700 text-sm">
        Failed to load model info: {error}
      </div>
    );
  }

  if (!modelInfo) {
    return null;
  }

  const targetData = modelInfo.targets[selectedTarget];
  const winner = targetData.selected_model;

  const comparisonData = targetData.candidates.map((cand) => ({
    algorithm: cand.algorithm.replace("Multinomial ", ""),
    Accuracy: Number((cand.metrics.accuracy * 100).toFixed(2)),
    "Macro F1": Number((cand.metrics.macro_f1 * 100).toFixed(2)),
    Precision: Number((cand.metrics.precision * 100).toFixed(2)),
    Recall: Number((cand.metrics.recall * 100).toFixed(2)),
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-navy-900">Model Performance</h2>
          <p className="text-sm text-slate-500">
            Held-out test evaluation ({modelInfo.dataset.test_rows} tickets) across
            all four candidate algorithms.
          </p>
        </div>

        <div className="inline-flex rounded-lg bg-slate-200 p-1">
          <button
            type="button"
            onClick={() => setSelectedTarget("priority")}
            className={`px-4 py-1.5 rounded-md text-xs font-semibold transition-colors ${
              selectedTarget === "priority"
                ? "bg-navy-700 text-white shadow-sm"
                : "text-slate-700 hover:text-navy-900"
            }`}
          >
            Priority Classifier
          </button>
          <button
            type="button"
            onClick={() => setSelectedTarget("routing_queue")}
            className={`px-4 py-1.5 rounded-md text-xs font-semibold transition-colors ${
              selectedTarget === "routing_queue"
                ? "bg-navy-700 text-white shadow-sm"
                : "text-slate-700 hover:text-navy-900"
            }`}
          >
            Routing Queue Classifier
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Accuracy"
          value={`${(winner.metrics.accuracy * 100).toFixed(2)}%`}
          subtitle={`Selected: ${winner.algorithm}`}
          accent="navy"
        />
        <MetricCard
          title="Macro F1"
          value={`${(winner.metrics.macro_f1 * 100).toFixed(2)}%`}
          subtitle="Primary selection criterion"
          accent="emerald"
        />
        <MetricCard
          title="Macro Precision"
          value={`${(winner.metrics.precision * 100).toFixed(2)}%`}
          subtitle={`Run ${winner.mlflow_run_id.slice(0, 8)}`}
          accent="navy"
        />
        <MetricCard
          title="Macro Recall"
          value={`${(winner.metrics.recall * 100).toFixed(2)}%`}
          subtitle={`Trained in ${winner.training_duration_sec.toFixed(2)}s`}
          accent="navy"
        />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-navy-800 mb-4">
            Four-Model Comparison (%)
          </h3>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={comparisonData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="algorithm" tick={{ fontSize: 11, fill: "#334155" }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "#334155" }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: "12px" }} />
                <Bar dataKey="Accuracy" fill="#162d57" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Macro F1" fill="#0284c7" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Precision" fill="#0d9488" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Recall" fill="#6366f1" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <ConfusionMatrixTable
          data={winner.confusion_matrix}
          title={`Confusion Matrix — ${winner.algorithm} (${
            selectedTarget === "priority" ? "Priority" : "Routing Queue"
          })`}
        />
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-navy-800 mb-4">
          Candidate Evaluation Summary
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <th className="py-2.5 px-3">Algorithm</th>
                <th className="py-2.5 px-3">Accuracy</th>
                <th className="py-2.5 px-3">Macro F1</th>
                <th className="py-2.5 px-3">Precision</th>
                <th className="py-2.5 px-3">Recall</th>
                <th className="py-2.5 px-3">Train Time</th>
                <th className="py-2.5 px-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {targetData.candidates.map((cand) => (
                <tr
                  key={cand.algorithm}
                  className={cand.selected ? "bg-navy-50/50" : "hover:bg-slate-50"}
                >
                  <td className="py-2.5 px-3 font-semibold text-navy-800">
                    {cand.algorithm}
                  </td>
                  <td className="py-2.5 px-3 font-mono">
                    {(cand.metrics.accuracy * 100).toFixed(2)}%
                  </td>
                  <td className="py-2.5 px-3 font-mono">
                    {(cand.metrics.macro_f1 * 100).toFixed(2)}%
                  </td>
                  <td className="py-2.5 px-3 font-mono">
                    {(cand.metrics.precision * 100).toFixed(2)}%
                  </td>
                  <td className="py-2.5 px-3 font-mono">
                    {(cand.metrics.recall * 100).toFixed(2)}%
                  </td>
                  <td className="py-2.5 px-3 font-mono text-xs text-slate-600">
                    {cand.training_duration_sec.toFixed(3)}s
                  </td>
                  <td className="py-2.5 px-3">
                    {cand.selected ? (
                      <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800">
                        Selected
                      </span>
                    ) : (
                      <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-slate-100 text-slate-600">
                        Evaluated
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
