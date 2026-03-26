"use client";
import { useState } from "react";
import { startScan, getScanStatus, getResults } from "@/lib/api";

type ScanPhase = "idle" | "harvesting" | "profiling" | "simulating" | "complete" | "error";

const phaseLabels: Record<string, string> = {
  harvesting: "Agent A: Harvesting deep metadata...",
  profiling: "Agent B: Profiling with local LLM...",
  simulating: "Agent C: Simulating adversarial attacks...",
};

function detectPlatform(url: string): string {
  if (/linkedin\.com/i.test(url)) return "🔗 LinkedIn";
  if (/twitter\.com|x\.com/i.test(url)) return "🐦 Twitter/X";
  if (/github\.com/i.test(url)) return "🐙 GitHub";
  if (/facebook\.com/i.test(url)) return "📘 Facebook";
  return "🌐 Website";
}

interface Props {
  onResult: (result: any) => void;
}

export default function ScanInput({ onResult }: Props) {
  const [url, setUrl] = useState("");
  const [phase, setPhase] = useState<ScanPhase>("idle");
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState("");

  const handleScan = async () => {
    if (!url.trim()) return;
    setPhase("harvesting");
    setProgress(0);
    setError("");
    onResult(null);

    try {
      const { scan_id } = await startScan(url.trim());
      // Poll for status
      const poll = setInterval(async () => {
        try {
          const status = await getScanStatus(scan_id);
          setPhase(status.status);
          setProgress(status.progress || 0);
          if (status.status === "complete") {
            clearInterval(poll);
            const results = await getResults(scan_id);
            onResult(results);
          } else if (status.status === "error") {
            clearInterval(poll);
            setError(status.error || "Scan failed");
          }
        } catch {
          clearInterval(poll);
          setError("Lost connection to backend");
          setPhase("error");
        }
      }, 2000);
    } catch {
      setError("Failed to start scan — is the backend running?");
      setPhase("error");
    }
  };

  const scanning = !["idle", "complete", "error"].includes(phase);
  const platform = url ? detectPlatform(url) : "";

  return (
    <div className="glass rounded-3xl p-8 glow-cyan">
      <div className="flex items-center gap-3 mb-2">
        <span className="text-3xl">👁️</span>
        <div>
          <h2 className="text-xl font-bold text-white">ShadowProfile Elite</h2>
          <p className="text-[#938F99] text-sm">Adversarial Privacy Audit — See what AI knows about you</p>
        </div>
      </div>

      <div className="mt-6 flex gap-3">
        <div className="flex-1 relative">
          <input
            type="text"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !scanning && handleScan()}
            placeholder="Paste a public profile URL (LinkedIn, Twitter, GitHub, website...)"
            disabled={scanning}
            className="w-full bg-[#1C1B1F]/60 border border-[#938F99]/15 rounded-xl px-4 py-4 text-sm
              text-[#E6E1E5] placeholder-[#938F99]/50 focus:outline-none focus:border-[#00D4FF]/40
              backdrop-blur-sm transition disabled:opacity-50"
          />
          {platform && !scanning && (
            <span className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-[#938F99]">{platform}</span>
          )}
        </div>
        <button
          onClick={handleScan}
          disabled={scanning || !url.trim()}
          className="glass-accent hover:bg-[#00D4FF]/15 disabled:opacity-40 text-[#00D4FF]
            font-semibold px-8 py-4 rounded-xl transition-all text-sm whitespace-nowrap"
        >
          {scanning ? "Scanning..." : "Begin Audit"}
        </button>
      </div>

      {/* Progress indicator */}
      {scanning && (
        <div className="mt-6">
          <div className="flex justify-between items-center mb-2">
            <span className="text-sm text-[#00D4FF] animate-pulse-slow">{phaseLabels[phase] || "Processing..."}</span>
            <span className="text-xs text-[#938F99]">{progress}%</span>
          </div>
          <div className="h-1.5 rounded-full bg-[#49454F]/50 overflow-hidden">
            <div
              className="h-full rounded-full bg-gradient-to-r from-[#00D4FF] to-[#7B61FF] transition-all duration-500"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>
      )}

      {error && (
        <div className="mt-4 glass-danger rounded-xl p-3 text-center">
          <span className="text-[#FF3366] text-sm">{error}</span>
        </div>
      )}
    </div>
  );
}
