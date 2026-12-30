import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Cpu,
  Flame,
  Ticket,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { MetricCard } from "../components/MetricCard";
import type { ModelInfoResponse, MonitoringMetricsResponse } from "../types/api";

interface OverviewPageProps {
  metrics: MonitoringMetricsResponse | null;
  modelInfo: ModelInfoResponse | null;
  loading: boolean;
  error: string | null;
}

const PRIORITY_COLORS: Record<string, string> = {
  Low: "#64748b",
  Medium: "#0284c7",
  High: "#f59e0b",
  Critical: "#e11d48",
};

const QUEUE_COLORS = ["#162d57", "#1e40af", "#0284c7", "#0d9488"];

export function OverviewPage({
  metrics,
  modelInfo,
  loading,
  error,
}: OverviewPageProps) {
  if (loading && !metrics && !modelInfo) {
    return (
      <div className="p-8 text-sm text-slate-500">
        Loading live overview metrics from FastAPI...
      </div>
    );
  }

  if (error && !metrics && !modelInfo) {
    return (
      <div className="p-6 bg-rose-50 border border-rose-200 rounded-xl text-rose-700 text-sm">
        Failed to load backend metrics: {error}
      </div>
    );
  }

  const totalTickets = metrics?.total_predictions ?? 0;
  const criticalTickets = metrics?.priority_distribution?.Critical ?? 0;
  const highTickets = metrics?.priority_distribution?.High ?? 0;
  const priorityAccuracy =
    modelInfo?.targets?.priority?.selected_model?.metrics?.accuracy ?? 0;
  const queueAccuracy =
    modelInfo?.targets?.routing_queue?.selected_model?.metrics?.accuracy ?? 0;
  const avgLatency = metrics?.average_latency_ms ?? 0;
  const modelVersion = modelInfo?.model_version ?? "Unavailable";

  const priorityChartData = Object.entries(
    metrics?.priority_distribution ?? {
      Low: 0,
      Medium: 0,
      High: 0,
      Critical: 0,
    }
  ).map(([name, count]) => ({ name, count }));

  const queueChartData = Object.entries(
    metrics?.queue_distribution ?? {
      Technical: 0,
      Billing: 0,
      Account: 0,
      General: 0,
    }
  ).map(([name, count]) => ({ name, count }));

  const recentLogs = (metrics?.recent_predictions ?? []).filter((item) => !item.error);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-navy-900">Operations Overview</h2>
          <p className="text-sm text-slate-500">
            Real-time ticket triage telemetry and active model summary.
          </p>
        </div>
        {modelInfo && (
          <div className="px-3.5 py-1.5 rounded-full bg-navy-50 border border-navy-200 text-xs font-medium text-navy-700">
            Trained on {modelInfo.dataset.train_rows} / Tested on{" "}
            {modelInfo.dataset.test_rows} tickets
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
        <MetricCard
          title="Total Classified Tickets"
          value={totalTickets}
          subtitle="Live inference requests recorded"
          icon={<Ticket className="w-5 h-5" />}
          accent="navy"
        />
        <MetricCard
          title="Critical Tickets"
          value={criticalTickets}
          subtitle="Immediate SLA escalation required"
          icon={<Flame className="w-5 h-5 text-rose-600" />}
          accent="rose"
        />
        <MetricCard
          title="High Priority Tickets"
          value={highTickets}
          subtitle="Urgent attention queue"
          icon={<AlertTriangle className="w-5 h-5 text-amber-500" />}
          accent="amber"
        />
        <MetricCard
          title="Model Accuracy"
          value={`${(priorityAccuracy * 100).toFixed(1)}% / ${(
            queueAccuracy * 100
          ).toFixed(1)}%`}
          subtitle="Priority / Routing Queue (test set)"
          icon={<CheckCircle2 className="w-5 h-5 text-emerald-600" />}
          accent="emerald"
        />
        <MetricCard
          title="Average Inference Latency"
          value={`${avgLatency.toFixed(2)} ms`}
          subtitle="Measured end-to-end prediction time"
          icon={<Clock className="w-5 h-5" />}
          accent="navy"
        />
        <MetricCard
          title="Model Version"
          value={modelVersion}
          subtitle={
            modelInfo
              ? `${modelInfo.targets.priority.selected_model.algorithm} & ${modelInfo.targets.routing_queue.selected_model.algorithm}`
              : "No manifest loaded"
          }
          icon={<Cpu className="w-5 h-5" />}
          accent="navy"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-navy-800 mb-4">
            Priority Distribution (Live Predictions)
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={priorityChartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 12, fill: "#334155" }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#334155" }} />
                <Tooltip />
                <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                  {priorityChartData.map((entry) => (
                    <Cell
                      key={entry.name}
                      fill={PRIORITY_COLORS[entry.name] || "#162d57"}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-navy-800 mb-4">
            Department Distribution (Live Predictions)
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={queueChartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 12, fill: "#334155" }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: "#334155" }} />
                <Tooltip />
                <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                  {queueChartData.map((entry, idx) => (
                    <Cell
                      key={entry.name}
                      fill={QUEUE_COLORS[idx % QUEUE_COLORS.length]}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-navy-800 mb-4">
          Recent Predictions
        </h3>
        {recentLogs.length === 0 ? (
          <p className="text-sm text-slate-500 py-4">
            No live predictions logged yet. Classify a ticket to populate this feed.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                  <th className="py-2.5 px-3">Request ID</th>
                  <th className="py-2.5 px-3">Subject</th>
                  <th className="py-2.5 px-3">Priority</th>
                  <th className="py-2.5 px-3">Department</th>
                  <th className="py-2.5 px-3">Confidence</th>
                  <th className="py-2.5 px-3">Latency</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {recentLogs.slice(0, 8).map((log) => (
                  <tr key={log.request_id} className="hover:bg-slate-50">
                    <td className="py-2.5 px-3 font-mono text-xs text-slate-600">
                      {log.request_id}
                    </td>
                    <td className="py-2.5 px-3 text-slate-800 max-w-xs truncate">
                      {log.input_metadata?.subject || "—"}
                    </td>
                    <td className="py-2.5 px-3">
                      <span className="inline-flex px-2.5 py-0.5 rounded-full text-xs font-semibold bg-navy-50 text-navy-700">
                        {log.priority_prediction}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-slate-700 font-medium">
                      {log.recommended_department}
                    </td>
                    <td className="py-2.5 px-3 text-xs text-slate-600">
                      {log.confidence
                        ? `${(log.confidence.priority * 100).toFixed(1)}% / ${(
                            log.confidence.routing_queue * 100
                          ).toFixed(1)}%`
                        : "—"}
                    </td>
                    <td className="py-2.5 px-3 text-xs font-mono text-slate-600">
                      {log.inference_latency_ms.toFixed(2)} ms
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
