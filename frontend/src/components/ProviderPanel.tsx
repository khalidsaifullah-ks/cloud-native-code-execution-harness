import { LlmConfig } from "../types/events";

export const PROVIDER_PRESETS: Record<string, { label: string; base_url: string; model: string }> = {
  default: { label: "Server Default (.env)", base_url: "", model: "" },
  openrouter: {
    label: "OpenRouter",
    base_url: "https://openrouter.ai/api/v1",
    model: "google/gemini-2.5-flash",
  },
  gemini: {
    label: "Google Gemini",
    base_url: "https://generativelanguage.googleapis.com/v1beta/openai/",
    model: "gemini-3-flash-preview",
  },
  openai: {
    label: "OpenAI",
    base_url: "https://api.openai.com/v1",
    model: "gpt-4o-mini",
  },
  groq: {
    label: "Groq",
    base_url: "https://api.groq.com/openai/v1",
    model: "llama-3.3-70b-versatile",
  },
  custom: { label: "Custom OpenAI-Compatible", base_url: "", model: "" },
};

interface Props {
  config: LlmConfig;
  onChange: (next: LlmConfig) => void;
}

export function ProviderPanel({ config, onChange }: Props) {
  const selectProvider = (provider: string) => {
    const preset = PROVIDER_PRESETS[provider] ?? PROVIDER_PRESETS.custom;
    onChange({
      provider,
      api_key: provider === "default" ? "" : config.api_key,
      base_url: preset.base_url,
      model: preset.model,
    });
  };

  const isDefault = config.provider === "default";

  return (
    <div className="border-b border-[#E2E0D8] bg-white px-4 py-3 text-xs">
      <div className="grid gap-2.5 sm:grid-cols-2">
        <label className="block">
          <span className="mb-1 block font-mono text-[11px] text-[#6B6A65]">provider</span>
          <select
            value={config.provider}
            onChange={(e) => selectProvider(e.target.value)}
            className="w-full rounded border border-[#D4D1C7] bg-[#F7F6F2] px-2.5 py-1.5 text-xs text-[#141413] focus:border-[#141413] focus:outline-none"
          >
            {Object.entries(PROVIDER_PRESETS).map(([id, p]) => (
              <option key={id} value={id}>
                {p.label}
              </option>
            ))}
          </select>
        </label>

        <label className="block">
          <span className="mb-1 block font-mono text-[11px] text-[#6B6A65]">model</span>
          <input
            type="text"
            list="model-suggestions"
            value={config.model}
            disabled={isDefault}
            onChange={(e) => onChange({ ...config, model: e.target.value })}
            placeholder={isDefault ? "from .env" : "model id"}
            className="w-full rounded border border-[#D4D1C7] bg-white px-2.5 py-1.5 font-mono text-xs text-[#141413] placeholder-[#8A8880] focus:border-[#141413] focus:outline-none disabled:bg-[#F7F6F2] disabled:text-[#8A8880]"
          />
          <datalist id="model-suggestions">
            <option value="gemini-3-flash-preview" />
            <option value="gemini-flash-latest" />
            <option value="gemini-flash-lite-latest" />
            <option value="gemini-2.5-flash" />
            <option value="gemini-2.5-pro" />
            <option value="google/gemini-2.5-flash" />
            <option value="gpt-4o-mini" />
            <option value="llama-3.3-70b-versatile" />
          </datalist>
        </label>

        <label className="block">
          <span className="mb-1 block font-mono text-[11px] text-[#6B6A65]">base_url</span>
          <input
            type="text"
            value={config.base_url}
            disabled={isDefault}
            onChange={(e) => onChange({ ...config, base_url: e.target.value })}
            placeholder={isDefault ? "from .env" : "https://..."}
            className="w-full rounded border border-[#D4D1C7] bg-white px-2.5 py-1.5 font-mono text-xs text-[#141413] placeholder-[#8A8880] focus:border-[#141413] focus:outline-none disabled:bg-[#F7F6F2] disabled:text-[#8A8880]"
          />
        </label>

        <label className="block">
          <span className="mb-1 block font-mono text-[11px] text-[#6B6A65]">
            api_key (stored locally)
          </span>
          <input
            type="password"
            value={config.api_key}
            disabled={isDefault}
            onChange={(e) => onChange({ ...config, api_key: e.target.value })}
            placeholder={isDefault ? "from .env" : "sk-..."}
            className="w-full rounded border border-[#D4D1C7] bg-white px-2.5 py-1.5 font-mono text-xs text-[#141413] placeholder-[#8A8880] focus:border-[#141413] focus:outline-none disabled:bg-[#F7F6F2] disabled:text-[#8A8880]"
          />
        </label>
      </div>
    </div>
  );
}
