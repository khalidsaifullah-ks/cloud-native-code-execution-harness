import { useEffect, useState } from "react";
import { ChatInput } from "./components/ChatInput";
import { MessageFeed } from "./components/MessageFeed";
import { ProviderPanel, PROVIDER_PRESETS } from "./components/ProviderPanel";
import { useHarnessStream } from "./hooks/useHarnessStream";
import { LlmConfig } from "./types/events";

const STORAGE_KEY = "harness_llm_config";
const DEFAULT_CFG: LlmConfig = { provider: "default", api_key: "", base_url: "", model: "" };

const dotColor: Record<string, string> = {
  Idle: "bg-[#8A8880]",
  "Sandbox Ready": "bg-[#1D4ED8]",
  Running: "bg-[#B45309]",
  Error: "bg-[#991B1B]",
};

export default function App() {
  const { runs, status, isStreaming, sendPrompt } = useHarnessStream();
  const [showProvider, setShowProvider] = useState(false);
  const [llmConfig, setLlmConfig] = useState<LlmConfig>(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      return raw ? { ...DEFAULT_CFG, ...JSON.parse(raw) } : DEFAULT_CFG;
    } catch {
      return DEFAULT_CFG;
    }
  });

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(llmConfig));
  }, [llmConfig]);

  const activeLabel =
    llmConfig.provider === "default"
      ? "env"
      : llmConfig.model || PROVIDER_PRESETS[llmConfig.provider]?.label || "custom";

  return (
    <div className="mx-auto flex h-screen max-w-3xl flex-col px-5 py-4">
      <header className="flex items-baseline justify-between border-b border-[#E2E0D8] pb-3">
        <div>
          <h1 className="font-mono text-sm font-medium tracking-tight text-[#141413]">
            coding-harness
          </h1>
          <p className="text-xs text-[#6B6A65]">
            isolated docker sandbox · sse trace · tar archive
          </p>
        </div>
        <div className="flex items-center gap-4 font-mono text-xs text-[#4A4945]">
          <button
            type="button"
            onClick={() => setShowProvider((s) => !s)}
            className="rounded border border-[#D4D1C7] px-2 py-0.5 text-[11px] hover:border-[#141413] hover:text-[#141413]"
          >
            model: {activeLabel}
          </button>
          <div className="flex items-center gap-2">
            <span className={`inline-block h-2 w-2 rounded-full ${dotColor[status]}`} />
            <span>{status.toLowerCase()}</span>
          </div>
        </div>
      </header>

      {showProvider && <ProviderPanel config={llmConfig} onChange={setLlmConfig} />}

      <MessageFeed runs={runs} onExample={(p) => sendPrompt(p, llmConfig)} />
      <ChatInput disabled={isStreaming} onSend={(p) => sendPrompt(p, llmConfig)} />
    </div>
  );
}
