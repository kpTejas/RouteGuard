import type {
  ExperimentsResponse,
  HealthResponse,
  ModelInfoResponse,
  MonitoringMetricsResponse,
  TicketPredictRequest,
  TicketPredictResponse,
} from "../types/api";

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    ...init,
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const errBody = await response.json();
      if (typeof errBody?.detail === "string") {
        message = errBody.detail;
      } else if (errBody?.error) {
        message = errBody.error;
      }
    } catch {
      // Keep default status error message
    }
    throw new Error(message);
  }

  return (await response.json()) as T;
}

export const api = {
  getHealth: () => requestJson<HealthResponse>("/health"),
  getModelInfo: () => requestJson<ModelInfoResponse>("/model-info"),
  getMetrics: () => requestJson<MonitoringMetricsResponse>("/metrics"),
  getExperiments: () => requestJson<ExperimentsResponse>("/experiments"),
  predictTicket: (payload: TicketPredictRequest) =>
    requestJson<TicketPredictResponse>("/predict", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
