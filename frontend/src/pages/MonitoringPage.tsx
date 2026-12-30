import { Activity, AlertOctagon, Clock, ShieldCheck } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { MetricCard } from "../components/MetricCard";
import type { MonitoringMetricsResponse } from "../types/api";

interface MonitoringPageProps {
  metrics: MonitoringMetricsResponse | null;
  loading: boolean;
  error: string | null;
}

export function MonitoringPage({
  metrics,
  loading,
  error,
}: MonitoringPageProps) {
  if (loading && !metrics) {
    return (
      <div className="p-8 text-sm text-slate-500">
        Loading structured inference logs and metrics...
      </div>
    );
  }

  if (error && !metrics) {
    return (
      <div className="p-6 bg-rose-50 border border-rose-200 rounded-xl text-rose-700 text-sm">
        Failed to load monitoring telemetry: {error}
      </div>
    );
  }

  if (!metrics) {
    return null;
  }

  const priorityData = Object.entries(metrics.priority_distribution).map(
    ([priority, count]) => ({ priority, count })
  );

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-navy-900">
          Inference Monitoring
        </h2>
        <p className="text-sm text-slate-500">
          Structured JSONL prediction logs, latency telemetry, and confidence
          diagnostics from logs/inference.jsonl.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Total Predictions"
          value={metrics.total_predictions}
          subtitle="Successful classifications"
          icon={<Activity className="w-5 h-5" />}
          accent="navy"
        />
        <MetricCard
          title="Average Latency"
          value={`${metrics.average_latency_ms.toFixed(2)} ms`}
          subtitle="Per-request inference time"
          icon={<Clock className="w-5 h-5" />}
          accent="navy"
        />
        <MetricCard
          title="Avg Confidence"
          value={`${(metrics.average_priority_confidence * 100).toFixed(
            1
          )}% / ${(metrics.average_queue_confidence * 100).toFixed(1)}%`}
          subtitle="Priority / Queue confidence"
          icon={<ShieldCheck className="w-5 h-5 text-emerald-600" />}
          accent="emerald"
        />
        <MetricCard
          title="Error Count"
          value={metrics.error_count}
          subtitle="Validation & runtime errors"
          icon={<AlertOctagon className="w-5 h-5 text-rose-600" />}
          accent={metrics.error_count > 0 ? "rose" : "emerald"}
        />
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-navy-800 mb-4">
          Priority Distribution
        </h3>
        <div className="h-60">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={priorityData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="priority" tick={{ fontSize: 12, fill: "#334155" }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#334155" }} />
              <Tooltip />
              <Bar dataKey="count" fill="#162d57" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-navy-800 mb-4">
          Prediction Logs (Most Recent First)
        </h3>
        {metrics.recent_predictions.length === 0 ? (
          <p className="text-sm text-slate-500 py-4">
            No inference events recorded in logs/inference.jsonl yet.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead>
                <tr className="border-b border-slate-200 uppercase text-slate-500">
                  <th className="py-2.5 px-3">Timestamp</th>
                  <th className="py-2.5 px-3">Request ID</th>
                  <th className="py-2.5 px-3">Priority</th>
                  <th className="py-2.5 px-3">Department</th>
                  <th className="py-2.5 px-3">Confidence</th>
                  <th className="py-2.5 px-3">Latency</th>
                  <th className="py-2.5 px-3">Model Version</th>
                  <th className="py-2.5 px-3">Status / Error</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {metrics.recent_predictions.map((entry, idx) => (
                  <tr key={`${entry.request_id}-${idx}`} className="hover:bg-slate-50">
                    <td className="py-2.5 px-3 font-mono text-slate-500 whitespace-nowrap">
                      {new Date(entry.timestamp).toLocaleString()}
                    </td>
                    <td className="py-2.5 px-3 font-mono text-slate-700">
                      {entry.request_id}
                    </td>
                    <td className="py-2.5 px-3 font-semibold text-navy-800">
                      {entry.priority_prediction || "—"}
                    </td>
                    <td className="py-2.5 px-3 text-slate-700">
                      {entry.recommended_department || "—"}
                    </td>
                    <td className="py-2.5 px-3 font-mono text-slate-600">
                      {entry.confidence
                        ? `${(entry.confidence.priority * 100).toFixed(1)}% / ${(
                            entry.confidence.routing_queue * 100
                          ).toFixed(1)}%`
                        : "—"}
                    </td>
                    <td className="py-2.5 px-3 font-mono text-slate-600">
                      {entry.inference_latency_ms.toFixed(2)} ms
                    </td>
                    <td className="py-2.5 px-3 font-mono text-slate-600">
                      {entry.model_version || "—"}
                    </td>
                    <td className="py-2.5 px-3">
                      {entry.error ? (
                        <span className="text-rose-600 font-medium">
                          {entry.error.slice(0, 60)}
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 font-semibold">
                          OK
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
