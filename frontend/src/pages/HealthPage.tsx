import { CheckCircle2, Cpu, Database, Server, XCircle } from "lucide-react";
import type { HealthResponse } from "../types/api";

interface HealthPageProps {
  health: HealthResponse | null;
  loading: boolean;
  error: string | null;
  onRefresh: () => void;
}

export function HealthPage({
  health,
  loading,
  error,
  onRefresh,
}: HealthPageProps) {
  if (loading && !health) {
    return (
      <div className="p-8 text-sm text-slate-500">
        Checking RouteGuard system health...
      </div>
    );
  }

  if (error && !health) {
    return (
      <div className="p-6 bg-rose-50 border border-rose-200 rounded-xl text-rose-700 text-sm">
        Backend unreachable: {error}
      </div>
    );
  }

  if (!health) {
    return null;
  }

  const cards = [
    {
      label: "FastAPI Backend",
      status: health.backend_status,
      ok: health.backend_status === "healthy",
      icon: Server,
      detail: `Uptime: ${health.uptime_seconds.toFixed(1)}s`,
    },
    {
      label: "Classification Models",
      status: health.model_status,
      ok: health.model_status === "healthy",
      icon: Cpu,
      detail: `Model Version: ${health.model_version || "Not loaded"}`,
    },
    {
      label: "MLflow Tracking Store",
      status: health.mlflow_status,
      ok: health.mlflow_status === "connected",
      icon: Database,
      detail: `URI: ${health.mlflow_tracking_uri}`,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-navy-900">System Health</h2>
          <p className="text-sm text-slate-500">
            Live readiness diagnostics across FastAPI, ML pipelines, and MLflow.
          </p>
        </div>

        <button
          type="button"
          onClick={onRefresh}
          className="px-4 py-2 rounded-lg bg-navy-700 hover:bg-navy-800 text-white text-xs font-semibold transition-colors"
        >
          Refresh Health Check
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {cards.map((card) => {
          const Icon = card.icon;
          return (
            <div
              key={card.label}
              className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3"
            >
              <div className="flex items-center justify-between">
                <div className="p-2.5 rounded-lg bg-navy-50 text-navy-700">
                  <Icon className="w-5 h-5" />
                </div>
                {card.ok ? (
                  <CheckCircle2 className="w-5 h-5 text-emerald-600" />
                ) : (
                  <XCircle className="w-5 h-5 text-rose-600" />
                )}
              </div>
              <div>
                <p className="text-xs uppercase font-semibold text-slate-500">
                  {card.label}
                </p>
                <p className="mt-1 text-lg font-bold text-navy-800 capitalize">
                  {card.status}
                </p>
                <p className="mt-1 text-xs text-slate-500 break-all">
                  {card.detail}
                </p>
              </div>
            </div>
          );
        })}
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-navy-800 mb-3">
          Application Metadata
        </h3>
        <dl className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-sm">
          <div className="p-3 rounded-lg bg-slate-50">
            <dt className="text-xs text-slate-500">Application</dt>
            <dd className="mt-1 font-semibold text-navy-800">{health.app_name}</dd>
          </div>
          <div className="p-3 rounded-lg bg-slate-50">
            <dt className="text-xs text-slate-500">Application Version</dt>
            <dd className="mt-1 font-mono font-semibold text-navy-800">
              v{health.app_version}
            </dd>
          </div>
          <div className="p-3 rounded-lg bg-slate-50">
            <dt className="text-xs text-slate-500">Overall Status</dt>
            <dd className="mt-1 font-semibold capitalize text-navy-800">
              {health.status}
            </dd>
          </div>
          <div className="p-3 rounded-lg bg-slate-50">
            <dt className="text-xs text-slate-500">MLflow UI</dt>
            <dd className="mt-1">
              <a
                href={health.mlflow_ui_url}
                target="_blank"
                rel="noreferrer"
                className="text-xs font-mono text-sky-700 hover:underline break-all"
              >
                {health.mlflow_ui_url}
              </a>
            </dd>
          </div>
        </dl>
      </div>
    </div>
  );
}
