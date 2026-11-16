export type HarnessStatus = "Idle" | "Running" | "Sandbox Ready" | "Error";

export interface LlmConfig {
  provider: string;
  api_key: string;
  base_url: string;
  model: string;
}

export interface TraceItem {
  step: number;
  name: string;
  args: Record<string, unknown>;
  exit_code?: number;
  output?: Record<string, unknown>;
}

export interface RunMessage {
  id: string;
  prompt: string;
  statusText: string;
  traces: TraceItem[];
  assistantReply?: string;
  downloadUrl?: string;
  error?: string;
}

export type SSEEvent =
  | { type: "status"; run_id: string; message: string }
  | { type: "tool_call"; step: number; name: string; args: Record<string, unknown> }
  | {
      type: "tool_result";
      step: number;
      name: string;
      exit_code: number;
      output: Record<string, unknown>;
    }
  | { type: "assistant_message"; content: string }
  | { type: "files_ready"; run_id: string; download_url: string }
  | { type: "error"; run_id?: string; message: string }
  | { type: "done"; run_id: string };
