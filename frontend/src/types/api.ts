export type CustomerTier = "Free" | "Standard" | "Pro" | "Enterprise";
export type Channel = "Email" | "Chat" | "Phone" | "Portal" | "API";

export interface TicketPredictRequest {
  subject: string;
  description: string;
  customer_tier: CustomerTier;
  past_escalations: number;
  hours_since_reply: number;
  channel: Channel;
}

export interface ConfidenceScores {
  priority: number;
  routing_queue: number;
  priority_probabilities: Record<string, number>;
  department_probabilities: Record<string, number>;
}

export interface TicketPredictResponse {
  request_id: string;
  priority_prediction: string;
  recommended_department: string;
  confidence_scores: ConfidenceScores;
  model_version: string;
  inference_latency_ms: number;
}

export interface HealthResponse {
  status: string;
  backend_status: string;
  model_status: string;
  mlflow_status: string;
  app_name: string;
  app_version: string;
  model_version: string | null;
  mlflow_tracking_uri: string;
  mlflow_ui_url: string;
  uptime_seconds: number;
}

export interface ModelMetrics {
  accuracy: number;
  macro_f1: number;
  precision: number;
  recall: number;
}

export interface ConfusionMatrixData {
  labels: string[];
  matrix: number[][];
}

export interface CandidateModelInfo {
  algorithm: string;
  mlflow_run_id: string;
  hyperparameters: Record<string, string | number | boolean>;
  training_duration_sec: number;
  metrics: ModelMetrics;
  confusion_matrix: ConfusionMatrixData;
  selected: boolean;
}

export interface TargetModelSummary {
  labels: string[];
  selected_model: CandidateModelInfo;
  candidates: CandidateModelInfo[];
}

export interface ModelInfoResponse {
  model_version: string;
  app_version: string;
  trained_at: string;
  experiment_name: string;
  experiment_id: string;
  dataset: {
    path: string;
    total_rows: number;
    train_rows: number;
    test_rows: number;
    random_seed: number;
    sha256: string;
  };
  targets: {
    priority: TargetModelSummary;
    routing_queue: TargetModelSummary;
  };
}

export interface PredictionLogEntry {
  request_id: string;
  timestamp: string;
  priority_prediction: string | null;
  recommended_department: string | null;
  confidence: {
    priority: number;
    routing_queue: number;
  } | null;
  model_version: string | null;
  inference_latency_ms: number;
  error: string | null;
  input_metadata?: {
    subject?: string;
    customer_tier?: string;
    channel?: string;
    past_escalations?: number;
    hours_since_reply?: number;
  };
}

export interface MonitoringMetricsResponse {
  total_predictions: number;
  error_count: number;
  average_latency_ms: number;
  average_priority_confidence: number;
  average_queue_confidence: number;
  priority_distribution: Record<string, number>;
  queue_distribution: Record<string, number>;
  recent_predictions: PredictionLogEntry[];
}

export interface MLflowRunItem {
  run_id: string;
  run_name: string;
  status: string;
  start_time: number;
  end_time: number | null;
  params: Record<string, string>;
  metrics: Record<string, number>;
}

export interface ExperimentsResponse {
  experiment_name: string;
  experiment_id: string | null;
  mlflow_tracking_uri: string;
  mlflow_ui_url: string;
  mlflow_status: string;
  total_runs: number;
  runs: MLflowRunItem[];
  selected_models: {
    priority?: CandidateModelInfo;
    routing_queue?: CandidateModelInfo;
  };
}
