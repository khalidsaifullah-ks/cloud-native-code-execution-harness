import { FormEvent, useState } from "react";

interface Props {
  disabled: boolean;
  onSend: (prompt: string) => void;
}

export function ChatInput({ disabled, onSend }: Props) {
  const [value, setValue] = useState("");

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!value.trim() || disabled) return;
    onSend(value);
    setValue("");
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="mt-3 flex items-center gap-2 border-t border-[#E2E0D8] pt-3"
    >
      <input
        type="text"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        placeholder="Describe a coding task to run in /workspace..."
        disabled={disabled}
        className="flex-1 rounded-md border border-[#D4D1C7] bg-white px-3 py-2 text-sm text-[#141413] placeholder-[#8A8880] focus:border-[#141413] focus:outline-none disabled:opacity-50"
      />
      <button
        type="submit"
        disabled={disabled || !value.trim()}
        className="rounded-md bg-[#141413] px-4 py-2 font-mono text-xs font-medium text-[#F7F6F2] transition-colors hover:bg-[#2C2C2A] disabled:cursor-not-allowed disabled:opacity-40"
      >
        {disabled ? "running..." : "run"}
      </button>
    </form>
  );
}
