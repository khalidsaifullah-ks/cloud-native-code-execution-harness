import { useState } from "react";
import { TraceItem } from "../types/events";

function summarizeArgs(args: Record<string, unknown>): string {
  if (typeof args.path === "string") return args.path;
  if (typeof args.command === "string") return args.command;
  return "";
}

export function ExecutionTrace({ trace }: { trace: TraceItem }) {
  const [open, setOpen] = useState(false);
  const done = trace.exit_code !== undefined;
  const ok = trace.exit_code === 0;
  const summary = summarizeArgs(trace.args);

  return (
    <div className="border-l-2 border-[#D4D1C7] pl-3 font-mono text-xs">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="flex w-full items-center justify-between gap-3 py-1 text-left hover:text-[#141413]"
      >
        <div className="min-w-0 truncate text-[#2C2C2A]">
          <span className="mr-2 text-[#8A8880]">{open ? "[-]" : "[+]"}</span>
          <span className="font-medium">{trace.name}</span>
          {summary && <span className="ml-2 text-[#6B6A65]">{summary}</span>}
        </div>
        {done ? (
          <span className={`shrink-0 ${ok ? "text-[#166534]" : "text-[#991B1B]"}`}>
            exit {trace.exit_code}
          </span>
        ) : (
          <span className="shrink-0 text-[#8A8880]">...</span>
        )}
      </button>

      {open && (
        <div className="my-1.5 space-y-2 rounded border border-[#E2E0D8] bg-white p-2.5 text-[11px] text-[#2C2C2A]">
          <div>
            <div className="mb-1 text-[#8A8880]">args</div>
            <pre className="overflow-x-auto whitespace-pre-wrap">
              {JSON.stringify(trace.args, null, 2)}
            </pre>
          </div>
          {trace.output && (
            <div className="border-t border-[#E2E0D8] pt-2">
              <div className="mb-1 text-[#8A8880]">output</div>
              <pre className="max-h-56 overflow-auto whitespace-pre-wrap">
                {JSON.stringify(trace.output, null, 2)}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
