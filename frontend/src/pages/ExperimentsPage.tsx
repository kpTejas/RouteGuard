import { ExternalLink, FlaskConical, Trophy } from "lucide-react";
import type { ExperimentsResponse } from "../types/api";

interface ExperimentsPageProps {
  experiments: ExperimentsResponse | null;
  loading: boolean;
  error: string | null;
}

export function ExperimentsPage({
  experiments,
  loading,
  error,
}: ExperimentsPageProps) {
  if (loading && !experiments) {
    return (
      <div className="p-8 text-sm text-slate-500">
        Loading MLflow experiment tracking data...
      </div>
    );
  }

  if (error && !experiments) {
    return (
      <div className="p-6 bg-rose-50 border border-rose-200 rounded-xl text-rose-700 text-sm">
        Failed to load MLflow experiments: {error}
      </div>
    );
  }

  if (!experiments) {
    return null;
  }

  const prioWinner = experiments.selected_models.priority;
  const queueWinner = experiments.selected_models.routing_queue;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-navy-900">
            Experiment Tracking
          </h2>
          <p className="text-sm text-slate-500">
            MLflow experiment runs, hyperparameters, and selected production
            models.
          </p>
        </div>

        <a
          href={experiments.mlflow_ui_url}
          target="_blank"
          rel="noreferrer"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-navy-700 hover:bg-navy-800 text-white text-xs font-semibold shadow-sm transition-colors"
        >
          <ExternalLink className="w-4 h-4" />
          Open MLflow UI
        </a>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm grid grid-cols-1 md:grid-cols-4 gap-4 text-sm">
        <div>
          <p className="text-xs uppercase font-semibold text-slate-500">
            Experiment Name
          </p>
          <p className="mt-1 font-semibold text-navy-800 flex items-center gap-1.5">
            <FlaskConical className="w-4 h-4 text-sky-600" />
            {experiments.experiment_name}
          </p>
        </div>
        <div>
          <p className="text-xs uppercase font-semibold text-slate-500">
            Experiment ID
          </p>
          <p className="mt-1 font-mono text-slate-700">
            {experiments.experiment_id || "—"}
          </p>
        </div>
        <div>
          <p className="text-xs uppercase font-semibold text-slate-500">
            MLflow Status
          </p>
          <span className="mt-1 inline-flex px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800">
            {experiments.mlflow_status}
          </span>
        </div>
        <div>
          <p className="text-xs uppercase font-semibold text-slate-500">
            Total Tracked Runs
          </p>
          <p className="mt-1 font-bold text-navy-800">{experiments.total_runs}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {[
          { title: "Selected Priority Model", model: prioWinner },
          { title: "Selected Routing Queue Model", model: queueWinner },
        ].map(({ title, model }) => (
          <div
            key={title}
            className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-navy-800">{title}</h3>
              <Trophy className="w-4 h-4 text-amber-500" />
            </div>
            {model ? (
              <>
                <p className="text-lg font-bold text-navy-700">
                  {model.algorithm}
                </p>
                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div className="p-2.5 rounded-lg bg-slate-50">
                    <span className="text-slate-500">Accuracy:</span>{" "}
                    <span className="font-mono font-semibold text-navy-800">
                      {(model.metrics.accuracy * 100).toFixed(2)}%
                    </span>
                  </div>
                  <div className="p-2.5 rounded-lg bg-slate-50">
                    <span className="text-slate-500">Macro F1:</span>{" "}
                    <span className="font-mono font-semibold text-navy-800">
                      {(model.metrics.macro_f1 * 100).toFixed(2)}%
                    </span>
                  </div>
                </div>
                <div>
                  <p className="text-xs font-semibold text-slate-500 mb-1">
                    Hyperparameters
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {Object.entries(model.hyperparameters).map(([k, v]) => (
                      <span
                        key={k}
                        className="px-2 py-0.5 rounded bg-navy-50 text-navy-700 font-mono text-[11px]"
                      >
                        {k}={String(v)}
                      </span>
                    ))}
                  </div>
                </div>
              </>
            ) : (
              <p className="text-xs text-slate-500">No selected model recorded.</p>
            )}
          </div>
        ))}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-navy-800 mb-4">
          MLflow Run History ({experiments.mlflow_tracking_uri})
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead>
              <tr className="border-b border-slate-200 uppercase text-slate-500">
                <th className="py-2.5 px-3">Run Name</th>
                <th className="py-2.5 px-3">Target</th>
                <th className="py-2.5 px-3">Algorithm</th>
                <th className="py-2.5 px-3">Accuracy</th>
                <th className="py-2.5 px-3">Macro F1</th>
                <th className="py-2.5 px-3">Duration</th>
                <th className="py-2.5 px-3">Hyperparameters</th>
                <th className="py-2.5 px-3">Run ID</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {experiments.runs.map((run) => {
                const hpEntries = Object.entries(run.params).filter(([k]) =>
                  k.startsWith("hp_")
                );
                return (
                  <tr key={run.run_id} className="hover:bg-slate-50">
                    <td className="py-2.5 px-3 font-medium text-navy-800">
                      {run.run_name}
                    </td>
                    <td className="py-2.5 px-3 text-slate-600">
                      {run.params.target || "—"}
                    </td>
                    <td className="py-2.5 px-3 font-semibold text-slate-800">
                      {run.params.algorithm || "—"}
                    </td>
                    <td className="py-2.5 px-3 font-mono">
                      {run.metrics.accuracy !== undefined
                        ? `${(run.metrics.accuracy * 100).toFixed(2)}%`
                        : "—"}
                    </td>
                    <td className="py-2.5 px-3 font-mono">
                      {run.metrics.macro_f1 !== undefined
                        ? `${(run.metrics.macro_f1 * 100).toFixed(2)}%`
                        : "—"}
                    </td>
                    <td className="py-2.5 px-3 font-mono text-slate-600">
                      {run.metrics.training_duration_sec !== undefined
                        ? `${run.metrics.training_duration_sec.toFixed(2)}s`
                        : "—"}
                    </td>
                    <td className="py-2.5 px-3">
                      <div className="flex flex-wrap gap-1">
                        {hpEntries.map(([k, v]) => (
                          <span
                            key={k}
                            className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-700 font-mono text-[10px]"
                          >
                            {k.replace(/^hp_/, "")}={v}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="py-2.5 px-3 font-mono text-slate-500">
                      {run.run_id.slice(0, 10)}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
