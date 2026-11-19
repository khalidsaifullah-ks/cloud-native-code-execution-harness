import ReactMarkdown from "react-markdown";
import { RunMessage } from "../types/events";
import { ExecutionTrace } from "./ExecutionTrace";

const EXAMPLES = [
  "Create a Python CLI calculator in /workspace/calc.py and test it with pytest",
  "Build a clean single-file HTML/CSS portfolio page in /workspace/index.html",
  "Write a Node.js script that parses JSON from stdin and formats it",
];

interface Props {
  runs: RunMessage[];
  onExample: (prompt: string) => void;
}

export function MessageFeed({ runs, onExample }: Props) {
  if (runs.length === 0) {
    return (
      <div className="flex flex-1 flex-col justify-center gap-3 py-8">
        <p className="text-sm text-[#4A4945]">
          Each task runs in a fresh container with <code className="text-xs">/workspace</code>{" "}
          exported as a <code className="text-xs">.tar</code> archive when done.
        </p>
        <div className="space-y-1.5">
          <div className="font-mono text-[11px] uppercase tracking-wider text-[#8A8880]">
            Examples
          </div>
          {EXAMPLES.map((ex) => (
            <button
              key={ex}
              type="button"
              onClick={() => onExample(ex)}
              className="block w-full rounded border border-[#E2E0D8] bg-white px-3 py-2 text-left text-xs text-[#2C2C2A] transition-colors hover:border-[#141413]"
            >
              {ex}
            </button>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 divide-y divide-[#E2E0D8] overflow-y-auto pr-1">
      {runs.map((run) => (
        <section key={run.id} className="space-y-3 py-5">
          <div className="flex items-baseline justify-between gap-4">
            <h2 className="text-sm font-medium text-[#141413]">{run.prompt}</h2>
            <span className="shrink-0 font-mono text-[11px] text-[#6B6A65]">
              {run.statusText}
            </span>
          </div>

          {run.traces.length > 0 && (
            <div className="space-y-1">
              {run.traces.map((t) => (
                <ExecutionTrace key={t.step} trace={t} />
              ))}
            </div>
          )}

          {run.assistantReply && (
            <div className="prose prose-sm max-w-none text-[#2C2C2A]">
              <ReactMarkdown>{run.assistantReply}</ReactMarkdown>
            </div>
          )}

          {run.error && (
            <div className="border-l-2 border-[#991B1B] pl-3 font-mono text-xs text-[#991B1B]">
              {run.error}
            </div>
          )}

          {run.downloadUrl && (
            <div>
              <a
                href={run.downloadUrl}
                className="inline-block rounded border border-[#141413] px-3 py-1.5 font-mono text-xs font-medium text-[#141413] transition-colors hover:bg-[#141413] hover:text-[#F7F6F2]"
              >
                download workspace.tar
              </a>
            </div>
          )}
        </section>
      ))}
    </div>
  );
}
