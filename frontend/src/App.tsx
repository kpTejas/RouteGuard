import { useCallback, useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { Sidebar, type PageKey } from "./components/Sidebar";
import { ClassifyPage } from "./pages/ClassifyPage";
import { ExperimentsPage } from "./pages/ExperimentsPage";
import { HealthPage } from "./pages/HealthPage";
import { MonitoringPage } from "./pages/MonitoringPage";
import { OverviewPage } from "./pages/OverviewPage";
import { PerformancePage } from "./pages/PerformancePage";
import { api } from "./services/api";
import type {
  ExperimentsResponse,
  HealthResponse,
  ModelInfoResponse,
  MonitoringMetricsResponse,
} from "./types/api";

export function App() {
  const [activePage, setActivePage] = useState<PageKey>("overview");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [modelInfo, setModelInfo] = useState<ModelInfoResponse | null>(null);
  const [metrics, setMetrics] = useState<MonitoringMetricsResponse | null>(null);
  const [experiments, setExperiments] = useState<ExperimentsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [h, m, met, exp] = await Promise.all([
        api.getHealth(),
        api.getModelInfo(),
        api.getMetrics(),
        api.getExperiments(),
      ]);
      setHealth(h);
      setModelInfo(m);
      setMetrics(met);
      setExperiments(exp);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to connect to API");
    } finally {
      setLoading(false);
    }
  }, []);

  const refreshMetricsOnly = useCallback(async () => {
    try {
      const met = await api.getMetrics();
      setMetrics(met);
    } catch {
      // Keep existing state if background refresh fails
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-slate-50">
      <Sidebar
        activePage={activePage}
        onSelectPage={setActivePage}
        modelVersion={health?.model_version || modelInfo?.model_version}
        systemStatus={health?.status}
      />

      <div className="flex-1 flex flex-col min-w-0">
        <header className="bg-white border-b border-slate-200 px-6 py-4 flex items-center justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-navy-600">
              Enterprise Helpdesk Intelligence
            </p>
            <h1 className="text-base font-bold text-navy-900">
              RouteGuard MLOps Console
            </h1>
          </div>

          <button
            type="button"
            onClick={loadAll}
            disabled={loading}
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-xs font-semibold text-navy-700 transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
            Sync Backend
          </button>
        </header>

        <main className="flex-1 p-6 max-w-7xl w-full mx-auto">
          {activePage === "overview" && (
            <OverviewPage
              metrics={metrics}
              modelInfo={modelInfo}
              loading={loading}
              error={error}
            />
          )}
          {activePage === "classify" && (
            <ClassifyPage onClassified={refreshMetricsOnly} />
          )}
          {activePage === "performance" && (
            <PerformancePage
              modelInfo={modelInfo}
              loading={loading}
              error={error}
            />
          )}
          {activePage === "experiments" && (
            <ExperimentsPage
              experiments={experiments}
              loading={loading}
              error={error}
            />
          )}
          {activePage === "monitoring" && (
            <MonitoringPage
              metrics={metrics}
              loading={loading}
              error={error}
            />
          )}
          {activePage === "health" && (
            <HealthPage
              health={health}
              loading={loading}
              error={error}
              onRefresh={loadAll}
            />
          )}
        </main>
      </div>
    </div>
  );
}

export default App;
