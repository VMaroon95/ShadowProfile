"use client";
import { useState } from "react";
import { generatePoison } from "@/lib/api";

const modes = [
  { id: "synonym", label: "Synonym Swap", desc: "Replace keywords with ML-confusing alternatives" },
  { id: "stealth", label: "Stealth Characters", desc: "Inject invisible zero-width characters" },
  { id: "sentiment", label: "Sentiment Neutral", desc: "Strip emotional signals from text" },
  { id: "full", label: "Full Protection", desc: "All techniques combined" },
];

export default function PoisonToolkit() {
  const [text, setText] = useState("");
  const [mode, setMode] = useState("full");
  const [result, setResult] = useState<{ poisoned: string; changes: { original: string; replacement: string; technique: string }[] } | null>(null);
  const [loading, setLoading] = useState(false);

  const handleGenerate = async () => {
    if (!text.trim()) return;
    setLoading(true);
    try {
      const res = await generatePoison(text.trim(), mode);
      setResult(res);
    } catch {
      alert("Failed — is the backend running?");
    }
    setLoading(false);
  };

  return (
    <div>
      <div className="flex items-center gap-2.5 mb-4">
        <div className="w-1 h-4 rounded-full bg-[#4ADE80]" />
        <h3 className="text-xs font-bold tracking-[0.15em] uppercase text-[#CAC4D0]">LLM Poisoning Toolkit</h3>
      </div>

      <div className="glass rounded-3xl p-6 space-y-5">
        <p className="text-[#938F99] text-sm">
          Generate countermeasures that break automated AI scrapers and sentiment analysis.
        </p>

        {/* Mode selector */}
        <div className="grid grid-cols-2 gap-2">
          {modes.map((m) => (
            <button
              key={m.id}
              onClick={() => setMode(m.id)}
              className={`p-3 rounded-xl text-left transition-all ${
                mode === m.id ? "glass-accent border-[#00D4FF]/30" : "glass hover:bg-white/5"
              }`}
            >
              <span className={`text-xs font-semibold ${mode === m.id ? "text-[#00D4FF]" : "text-[#E6E1E5]"}`}>
                {m.label}
              </span>
              <p className="text-[10px] text-[#938F99] mt-0.5">{m.desc}</p>
            </button>
          ))}
        </div>

        {/* Input */}
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Paste your bio, profile description, or any public text you want to protect..."
          rows={4}
          className="w-full bg-[#1C1B1F]/60 border border-[#938F99]/15 rounded-xl px-4 py-3 text-sm
            text-[#E6E1E5] placeholder-[#938F99]/50 focus:outline-none focus:border-[#00D4FF]/40
            backdrop-blur-sm transition resize-none"
        />

        <button
          onClick={handleGenerate}
          disabled={loading || !text.trim()}
          className="w-full glass-accent hover:bg-[#00D4FF]/15 disabled:opacity-40 text-[#00D4FF]
            font-semibold py-3 rounded-xl transition-all text-sm"
        >
          {loading ? "Generating..." : "🧪 Generate Countermeasure"}
        </button>

        {/* Results */}
        {result && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <span className="text-[10px] text-[#938F99] uppercase tracking-wider">Original</span>
                <div className="glass rounded-xl p-3 mt-1 min-h-[100px]">
                  <p className="text-sm text-[#CAC4D0] whitespace-pre-wrap">{text}</p>
                </div>
              </div>
              <div>
                <span className="text-[10px] text-[#4ADE80] uppercase tracking-wider">Protected</span>
                <div className="glass rounded-xl p-3 mt-1 min-h-[100px] border border-green-400/10">
                  <p className="text-sm text-[#E6E1E5] whitespace-pre-wrap">{result.poisoned}</p>
                </div>
              </div>
            </div>

            {/* Changes */}
            {result.changes.length > 0 && (
              <div className="glass rounded-xl p-4">
                <span className="text-[10px] text-[#938F99] uppercase tracking-wider">Changes Applied ({result.changes.length})</span>
                <div className="mt-2 space-y-1.5">
                  {result.changes.slice(0, 10).map((c, i) => (
                    <div key={i} className="flex items-center gap-2 text-xs">
                      <span className="text-red-300 line-through">{c.original}</span>
                      <span className="text-[#938F99]">→</span>
                      <span className="text-green-300">{c.replacement}</span>
                      <span className="text-[#938F99]/50 ml-auto text-[10px]">{c.technique}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <button
              onClick={() => { navigator.clipboard.writeText(result.poisoned); }}
              className="w-full glass text-[#4ADE80] font-semibold py-2.5 rounded-xl text-sm hover:bg-white/5 transition-all"
            >
              📋 Copy Protected Text
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
