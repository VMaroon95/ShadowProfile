"use client";
import { useState } from "react";

interface Props {
  email: {
    from: string;
    subject: string;
    body: string;
    data_points_used: string[];
  };
  attackVectors: { vector: string; severity: string; description: string }[];
}

export default function PhishingDemo({ email, attackVectors }: Props) {
  const [revealed, setRevealed] = useState(false);

  return (
    <div>
      <div className="flex items-center gap-2.5 mb-4">
        <div className="w-1 h-4 rounded-full bg-[#FF3366]" />
        <h3 className="text-xs font-bold tracking-[0.15em] uppercase text-[#CAC4D0]">Spear-Phishing Simulation</h3>
      </div>

      {/* Warning banner */}
      <div className="glass-danger rounded-2xl p-4 mb-4 text-center glow-red">
        <span className="text-[#FF3366] text-sm font-semibold">
          ⚠️ This is what an attacker could craft in 30 seconds using only your public data
        </span>
      </div>

      {/* Fake email */}
      <div className={`glass rounded-2xl overflow-hidden transition-all duration-500 ${!revealed ? "blur-sm" : ""}`}>
        {/* Email header */}
        <div className="border-b border-white/5 p-4 space-y-2">
          <div className="flex items-center gap-2">
            <span className="text-[#938F99] text-xs w-12">From:</span>
            <span className="text-sm text-[#E6E1E5] font-mono">{email.from}</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-[#938F99] text-xs w-12">Subject:</span>
            <span className="text-sm text-white font-semibold">{email.subject}</span>
          </div>
        </div>
        {/* Email body */}
        <div className="p-5">
          <pre className="text-sm text-[#CAC4D0] whitespace-pre-wrap font-sans leading-relaxed">
            {email.body}
          </pre>
        </div>
        {/* Data points used */}
        <div className="border-t border-white/5 p-4">
          <span className="text-[10px] text-[#938F99] uppercase tracking-wider">Data points exploited:</span>
          <div className="flex flex-wrap gap-1.5 mt-2">
            {email.data_points_used.map((dp, i) => (
              <span key={i} className="text-[10px] text-[#FF3366] bg-red-900/20 px-2 py-0.5 rounded-full border border-red-400/10">
                {dp}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Reveal toggle */}
      <button
        onClick={() => setRevealed(!revealed)}
        className="mt-4 w-full py-3 rounded-2xl glass-danger text-[#FF3366] font-semibold text-sm hover:bg-red-900/20 transition-all"
      >
        {revealed ? "🙈 Hide Email" : "👁️ Reveal Phishing Email"}
      </button>
    </div>
  );
}
