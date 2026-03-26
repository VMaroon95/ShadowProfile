"use client";

interface Archetype {
  name: string;
  confidence: number;
  evidence: string[];
}

interface AttackVector {
  vector: string;
  severity: string;
  description: string;
}

interface Props {
  archetypes: Archetype[];
  attackVectors: AttackVector[];
  softwareMentioned: string[];
  vocabularyDensity: number;
}

const severityColors: Record<string, string> = {
  critical: "text-red-300 bg-red-900/20 border-red-400/20",
  high: "text-orange-300 bg-orange-900/20 border-orange-400/20",
  medium: "text-amber-300 bg-amber-900/20 border-amber-400/20",
  low: "text-blue-300 bg-blue-900/20 border-blue-400/20",
};

export default function RiskReport({ archetypes, attackVectors, softwareMentioned, vocabularyDensity }: Props) {
  return (
    <div className="space-y-6">
      {/* Commercial Archetypes */}
      <Section title="Commercial Archetypes" accent="bg-[#FF3366]">
        <div className="grid gap-3">
          {archetypes.map((a, i) => (
            <div key={i} className="glass rounded-2xl p-4">
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm font-semibold text-[#E6E1E5]">{a.name}</span>
                <span className="text-xs font-bold text-[#00D4FF]">{Math.round(a.confidence * 100)}%</span>
              </div>
              <div className="h-1.5 rounded-full bg-[#49454F]/50 overflow-hidden mb-2">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-[#00D4FF] to-[#7B61FF]"
                  style={{ width: `${a.confidence * 100}%` }}
                />
              </div>
              <div className="flex flex-wrap gap-1.5">
                {a.evidence.map((e, j) => (
                  <span key={j} className="text-[10px] text-[#938F99] bg-white/5 px-2 py-0.5 rounded-full">{e}</span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </Section>

      {/* Attack Vectors */}
      <Section title="Top Attack Vectors" accent="bg-[#FF3366]">
        <div className="space-y-3">
          {attackVectors.map((v, i) => (
            <div key={i} className={`glass rounded-2xl p-4 border ${severityColors[v.severity]?.split(" ")[2] || ""}`}>
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm font-semibold text-[#E6E1E5]">{v.vector}</span>
                <span className={`text-xs font-bold px-2.5 py-1 rounded-lg uppercase ${severityColors[v.severity] || ""}`}>
                  {v.severity}
                </span>
              </div>
              <p className="text-[#938F99] text-xs">{v.description}</p>
            </div>
          ))}
        </div>
      </Section>

      {/* Software mentioned */}
      {softwareMentioned.length > 0 && (
        <Section title="Software & Tools Detected" accent="bg-[#FBBF24]">
          <div className="glass rounded-2xl p-4">
            <div className="flex flex-wrap gap-2">
              {softwareMentioned.map((s, i) => (
                <span key={i} className="glass-danger text-[#FF3366] text-xs font-mono px-3 py-1.5 rounded-lg">
                  ⚠️ {s}
                </span>
              ))}
            </div>
            <p className="text-[#938F99] text-xs mt-3">
              Specific software versions reveal your tech stack — attackers use this for targeted exploits.
            </p>
          </div>
        </Section>
      )}

      {/* Vocabulary density */}
      <Section title="Technical Vocabulary Density" accent="bg-[#00D4FF]">
        <div className="glass rounded-2xl p-5 text-center">
          <div className="text-4xl font-bold text-[#00D4FF] mb-2">
            {(vocabularyDensity * 100).toFixed(1)}%
          </div>
          <div className="h-2 rounded-full bg-[#49454F]/50 overflow-hidden max-w-xs mx-auto mb-3">
            <div
              className="h-full rounded-full bg-[#00D4FF]"
              style={{ width: `${vocabularyDensity * 100}%` }}
            />
          </div>
          <p className="text-[#938F99] text-xs">
            {vocabularyDensity > 0.5
              ? "High technical density — indicates expertise but also reveals specific knowledge domains attackers can exploit"
              : vocabularyDensity > 0.2
              ? "Moderate technical language — some exploitable signals present"
              : "Low technical vocabulary — less exploitable from a tech perspective"}
          </p>
        </div>
      </Section>
    </div>
  );
}

function Section({ title, accent, children }: { title: string; accent: string; children: React.ReactNode }) {
  return (
    <div>
      <div className="flex items-center gap-2.5 mb-4">
        <div className={`w-1 h-4 rounded-full ${accent}`} />
        <h3 className="text-xs font-bold tracking-[0.15em] uppercase text-[#CAC4D0]">{title}</h3>
      </div>
      {children}
    </div>
  );
}
