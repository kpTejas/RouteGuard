import {
  Activity,
  BarChart3,
  FlaskConical,
  HeartPulse,
  LayoutDashboard,
  Send,
  ShieldCheck,
} from "lucide-react";

export type PageKey =
  | "overview"
  | "classify"
  | "performance"
  | "experiments"
  | "monitoring"
  | "health";

interface SidebarProps {
  activePage: PageKey;
  onSelectPage: (page: PageKey) => void;
  modelVersion?: string | null;
  systemStatus?: string;
}

const NAV_ITEMS: { key: PageKey; label: string; icon: typeof LayoutDashboard }[] = [
  { key: "overview", label: "Overview", icon: LayoutDashboard },
  { key: "classify", label: "Ticket Classification", icon: Send },
  { key: "performance", label: "Model Performance", icon: BarChart3 },
  { key: "experiments", label: "Experiment Tracking", icon: FlaskConical },
  { key: "monitoring", label: "Monitoring", icon: Activity },
  { key: "health", label: "System Health", icon: HeartPulse },
];

export function Sidebar({
  activePage,
  onSelectPage,
  modelVersion,
  systemStatus,
}: SidebarProps) {
  const isHealthy = systemStatus === "healthy";

  return (
    <aside className="w-full md:w-64 md:min-h-screen bg-gradient-to-b from-navy-900 via-navy-800 to-navy-700 text-white flex flex-col justify-between shrink-0 shadow-xl">
      <div>
        <div className="px-6 py-6 border-b border-white/10">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-white/15 border border-white/20 flex items-center justify-center">
              <ShieldCheck className="w-6 h-6 text-sky-300" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight text-white">RouteGuard</h1>
              <p className="text-xs text-navy-200">MLOps Ticket Triage</p>
            </div>
          </div>
        </div>

        <nav className="p-4 space-y-1.5">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activePage === item.key;
            return (
              <button
                key={item.key}
                type="button"
                onClick={() => onSelectPage(item.key)}
                className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? "bg-white text-navy-800 shadow-sm"
                    : "text-navy-100 hover:bg-white/10 hover:text-white"
                }`}
              >
                <Icon className={`w-4 h-4 ${active ? "text-navy-700" : "text-sky-300"}`} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      <div className="p-4 m-4 rounded-xl bg-white/10 border border-white/15 text-xs space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-navy-200">API Status</span>
          <span className="inline-flex items-center gap-1.5 font-medium text-white">
            <span
              className={`w-2 h-2 rounded-full ${
                isHealthy ? "bg-emerald-400" : "bg-amber-400"
              }`}
            />
            {systemStatus || "checking"}
          </span>
        </div>
        <div className="flex items-center justify-between gap-2">
          <span className="text-navy-200">Model</span>
          <span className="font-mono text-[11px] text-sky-200 truncate">
            {modelVersion || "not loaded"}
          </span>
        </div>
      </div>
    </aside>
  );
}
