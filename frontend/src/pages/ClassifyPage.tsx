import { useState, type FormEvent } from "react";
import { Loader2, Send, Sparkles } from "lucide-react";
import { api } from "../services/api";
import type {
  Channel,
  CustomerTier,
  TicketPredictRequest,
  TicketPredictResponse,
} from "../types/api";

interface ClassifyPageProps {
  onClassified: () => void;
}

const SAMPLE_TICKETS: { label: string; data: TicketPredictRequest }[] = [
  {
    label: "Critical API Outage",
    data: {
      subject: "[URGENT] Production service outage affecting ingest-api",
      description:
        "Our integration with ingest-api started failing 2 hours ago with HTTP 502 errors. Entire team is blocked and system is down; immediate escalation required.",
      customer_tier: "Enterprise",
      channel: "API",
      past_escalations: 3,
      hours_since_reply: 14.5,
    },
  },
  {
    label: "Billing Invoice Dispute",
    data: {
      subject: "Duplicate charge on invoice #48210",
      description:
        "Our finance team noticed an unexpected charge of $1200 on invoice #48210 for November. Please review seat count and issue credit if applicable.",
      customer_tier: "Pro",
      channel: "Email",
      past_escalations: 1,
      hours_since_reply: 9.0,
    },
  },
  {
    label: "SSO Login Lockout",
    data: {
      subject: "SSO SAML login loop locking out team members",
      description:
        "Users authenticating through Okta SAML SSO are redirected in a loop and locked out of their workspace. Multiple users blocked from signing in.",
      customer_tier: "Enterprise",
      channel: "Phone",
      past_escalations: 2,
      hours_since_reply: 6.0,
    },
  },
  {
    label: "General Product Question",
    data: {
      subject: "Question about upcoming roadmap for custom-reports",
      description:
        "Could you point us to documentation explaining how custom-reports works for distributed teams? No urgency; simply seeking clarification for future planning.",
      customer_tier: "Free",
      channel: "Portal",
      past_escalations: 0,
      hours_since_reply: 2.0,
    },
  },
];

const PRIORITY_BADGE: Record<string, string> = {
  Critical: "bg-rose-100 text-rose-800 border-rose-200",
  High: "bg-amber-100 text-amber-800 border-amber-200",
  Medium: "bg-sky-100 text-sky-800 border-sky-200",
  Low: "bg-slate-100 text-slate-700 border-slate-200",
};

export function ClassifyPage({ onClassified }: ClassifyPageProps) {
  const [form, setForm] = useState<TicketPredictRequest>({
    subject: "",
    description: "",
    customer_tier: "Pro",
    channel: "Email",
    past_escalations: 0,
    hours_since_reply: 4,
  });

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<TicketPredictResponse | null>(null);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const response = await api.predictTicket(form);
      setResult(response);
      onClassified();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Prediction failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-navy-900">
            Ticket Classification
          </h2>
          <p className="text-sm text-slate-500">
            Submit a support ticket to run real-time FastAPI priority and routing
            inference.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {SAMPLE_TICKETS.map((sample) => (
            <button
              key={sample.label}
              type="button"
              onClick={() => {
                setForm(sample.data);
                setError(null);
              }}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-lg bg-white border border-slate-200 text-navy-700 hover:bg-navy-50 transition-colors"
            >
              <Sparkles className="w-3.5 h-3.5 text-sky-600" />
              {sample.label}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <form
          onSubmit={handleSubmit}
          className="lg:col-span-7 bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4"
        >
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
              Ticket Subject
            </label>
            <input
              type="text"
              required
              minLength={3}
              value={form.subject}
              onChange={(e) => setForm({ ...form, subject: e.target.value })}
              placeholder="e.g., Production API returning 502 Bad Gateway"
              className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-navy-500"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
              Description
            </label>
            <textarea
              required
              minLength={5}
              rows={5}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="Describe the customer issue, error details, and business impact..."
              className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-navy-500"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
                Customer Tier
              </label>
              <select
                value={form.customer_tier}
                onChange={(e) =>
                  setForm({
                    ...form,
                    customer_tier: e.target.value as CustomerTier,
                  })
                }
                className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-navy-500"
              >
                <option value="Free">Free</option>
                <option value="Standard">Standard</option>
                <option value="Pro">Pro</option>
                <option value="Enterprise">Enterprise</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
                Communication Channel
              </label>
              <select
                value={form.channel}
                onChange={(e) =>
                  setForm({ ...form, channel: e.target.value as Channel })
                }
                className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-navy-500"
              >
                <option value="Email">Email</option>
                <option value="Chat">Chat</option>
                <option value="Phone">Phone</option>
                <option value="Portal">Portal</option>
                <option value="API">API</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
                Previous Escalation Count
              </label>
              <input
                type="number"
                min={0}
                max={100}
                required
                value={form.past_escalations}
                onChange={(e) =>
                  setForm({
                    ...form,
                    past_escalations: Math.max(0, Number(e.target.value)),
                  })
                }
                className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-navy-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-600 mb-1.5">
                Response Waiting Time (Hours)
              </label>
              <input
                type="number"
                min={0}
                max={8760}
                step="0.5"
                required
                value={form.hours_since_reply}
                onChange={(e) =>
                  setForm({
                    ...form,
                    hours_since_reply: Math.max(0, Number(e.target.value)),
                  })
                }
                className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-navy-500"
              />
            </div>
          </div>

          {error && (
            <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-700 text-xs">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full inline-flex items-center justify-center gap-2 px-5 py-3 rounded-lg bg-navy-700 hover:bg-navy-800 disabled:opacity-60 text-white font-semibold text-sm transition-colors"
          >
            {submitting ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Send className="w-4 h-4" />
            )}
            {submitting ? "Classifying..." : "Classify Ticket"}
          </button>
        </form>

        <div className="lg:col-span-5 bg-white rounded-xl border border-slate-200 p-6 shadow-sm flex flex-col justify-between">
          {!result ? (
            <div className="my-auto text-center py-12 space-y-2">
              <p className="text-sm font-semibold text-navy-800">
                Ready for Live Inference
              </p>
              <p className="text-xs text-slate-500 max-w-xs mx-auto">
                Enter ticket details or select a sample scenario, then click
                Classify Ticket to inspect the model prediction.
              </p>
            </div>
          ) : (
            <div className="space-y-5">
              <div className="flex items-center justify-between border-b border-slate-100 pb-4">
                <div>
                  <p className="text-xs uppercase font-semibold text-slate-500">
                    Prediction Result
                  </p>
                  <p className="font-mono text-xs text-slate-500 mt-0.5">
                    ID: {result.request_id}
                  </p>
                </div>
                <span className="text-xs font-mono px-2.5 py-1 rounded bg-slate-100 text-slate-700">
                  {result.inference_latency_ms.toFixed(2)} ms
                </span>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
                  <p className="text-xs text-slate-500 font-medium">
                    Predicted Priority
                  </p>
                  <span
                    className={`mt-2 inline-flex px-3 py-1 rounded-full text-sm font-bold border ${
                      PRIORITY_BADGE[result.priority_prediction] ||
                      "bg-navy-100 text-navy-800"
                    }`}
                  >
                    {result.priority_prediction}
                  </span>
                  <p className="mt-2 text-xs text-slate-600">
                    Confidence:{" "}
                    <span className="font-semibold">
                      {(result.confidence_scores.priority * 100).toFixed(1)}%
                    </span>
                  </p>
                </div>

                <div className="p-4 rounded-xl bg-slate-50 border border-slate-200">
                  <p className="text-xs text-slate-500 font-medium">
                    Recommended Queue
                  </p>
                  <p className="mt-2 text-lg font-bold text-navy-800">
                    {result.recommended_department}
                  </p>
                  <p className="mt-2 text-xs text-slate-600">
                    Confidence:{" "}
                    <span className="font-semibold">
                      {(result.confidence_scores.routing_queue * 100).toFixed(1)}%
                    </span>
                  </p>
                </div>
              </div>

              <div className="space-y-3">
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Priority Probabilities
                </p>
                {Object.entries(
                  result.confidence_scores.priority_probabilities
                ).map(([label, prob]) => (
                  <div key={label} className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span className="font-medium text-slate-700">{label}</span>
                      <span className="font-mono text-slate-600">
                        {(prob * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                      <div
                        className="h-full bg-navy-600 rounded-full transition-all"
                        style={{ width: `${Math.round(prob * 100)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>

              <div className="space-y-3">
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Department Probabilities
                </p>
                {Object.entries(
                  result.confidence_scores.department_probabilities
                ).map(([label, prob]) => (
                  <div key={label} className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span className="font-medium text-slate-700">{label}</span>
                      <span className="font-mono text-slate-600">
                        {(prob * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                      <div
                        className="h-full bg-sky-600 rounded-full transition-all"
                        style={{ width: `${Math.round(prob * 100)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>

              <div className="pt-3 border-t border-slate-100 flex items-center justify-between text-xs text-slate-500">
                <span>Model Version</span>
                <span className="font-mono text-navy-700 font-medium">
                  {result.model_version}
                </span>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
