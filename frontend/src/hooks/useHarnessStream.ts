import { useState } from "react";
import { HarnessStatus, LlmConfig, RunMessage, SSEEvent } from "../types/events";

export function useHarnessStream() {
  const [runs, setRuns] = useState<RunMessage[]>([]);
  const [status, setStatus] = useState<HarnessStatus>("Idle");
  const [isStreaming, setIsStreaming] = useState(false);

  const updateLatest = (updater: (run: RunMessage) => RunMessage) => {
    setRuns((prev) => {
      if (prev.length === 0) return prev;
      const next = [...prev];
      next[next.length - 1] = updater(next[next.length - 1]);
      return next;
    });
  };

  const applyEvent = (ev: SSEEvent) => {
    if (ev.type === "status") {
      setStatus("Sandbox Ready");
      updateLatest((r) => ({ ...r, statusText: ev.message }));
    } else if (ev.type === "tool_call") {
      setStatus("Running");
      updateLatest((r) => ({
        ...r,
        traces: [...r.traces, { step: ev.step, name: ev.name, args: ev.args }],
      }));
    } else if (ev.type === "tool_result") {
      updateLatest((r) => ({
        ...r,
        traces: r.traces.map((t) =>
          t.step === ev.step ? { ...t, exit_code: ev.exit_code, output: ev.output } : t
        ),
      }));
    } else if (ev.type === "assistant_message") {
      updateLatest((r) => ({ ...r, assistantReply: ev.content }));
    } else if (ev.type === "files_ready") {
      updateLatest((r) => ({ ...r, downloadUrl: ev.download_url }));
    } else if (ev.type === "error") {
      setStatus("Error");
      updateLatest((r) => ({ ...r, error: ev.message }));
    } else if (ev.type === "done") {
      setStatus("Idle");
    }
  };

  const sendPrompt = async (prompt: string, llmConfig?: LlmConfig) => {
    const trimmed = prompt.trim();
    if (!trimmed || isStreaming) return;

    setIsStreaming(true);
    setStatus("Running");
    setRuns((prev) => [
      ...prev,
      { id: crypto.randomUUID(), prompt: trimmed, statusText: "Acquiring sandbox...", traces: [] },
    ]);

    const useCustom = llmConfig && llmConfig.provider !== "default" && llmConfig.api_key.trim();
    const payload = {
      prompt: trimmed,
      ...(useCustom
        ? {
            llm_config: {
              api_key: llmConfig.api_key.trim(),
              base_url: llmConfig.base_url.trim() || undefined,
              model: llmConfig.model.trim() || undefined,
            },
          }
        : {}),
    };

    try {
      const res = await fetch("/api/send_message", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok || !res.body) throw new Error(`HTTP ${res.status}`);

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n\n");
        buffer = lines.pop() ?? "";
        for (const block of lines) {
          const line = block.split("\n").find((l) => l.startsWith("data: "));
          if (!line) continue;
          applyEvent(JSON.parse(line.slice(6)) as SSEEvent);
        }
      }
    } catch (err) {
      setStatus("Error");
      updateLatest((r) => ({
        ...r,
        error: err instanceof Error ? err.message : "Stream failed",
      }));
    } finally {
      setIsStreaming(false);
    }
  };

  return { runs, status, isStreaming, sendPrompt };
}
