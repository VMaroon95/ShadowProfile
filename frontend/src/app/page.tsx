"use client";
import { useState, useMemo } from "react";
import dynamic from "next/dynamic";
import ScanInput from "@/components/ScanInput";
import ExposureScore from "@/components/ExposureScore";
import RadarChart from "@/components/RadarChart";
import RiskReport from "@/components/RiskReport";
import PhishingDemo from "@/components/PhishingDemo";
import PoisonToolkit from "@/components/PoisonToolkit";

// Dynamic import for Three.js (SSR incompatible)
const DataCloud = dynamic(() => import("@/components/DataCloud"), { ssr: false });

export default function Home() {
  const [result, setResult] = useState<any>(null);

  // Transform harvest data into 3D data points
  const dataPoints = useMemo(() => {
    if (!result?.harvest) return [];
    const points: { label: string; category: string; risk: number }[] = [];
    const h = result.harvest;

    (h.technical_terms || []).forEach((t: string) =>
      points.push({ label: t, category: "technical", risk: 0.6 })
    );
    (h.software_mentioned || []).forEach((s: string) =>
      points.push({ label: s, category: "technical", risk: 0.85 })
    );
    (h.links_found || []).slice(0, 10).forEach((l: string) =>
      points.push({ label: new URL(l).hostname, category: "personal", risk: 0.4 })
    );

    // Add profile data points
    if (result.profile?.archetypes) {
      result.profile.archetypes.forEach((a: any) =>
        points.push({ label: a.name, category: "professional", risk: a.confidence })
      );
    }

    // Pad with generic points if too few
    if (points.length < 15) {
      const fillers = ["Name", "Location", "Job Title", "Company", "Education", "Skills", "Connections", "Activity"];
      fillers.slice(0, 15 - points.length).forEach((f) =>
        points.push({ label: f, category: "personal", risk: 0.2 + Math.random() * 0.5 })
      );
    }

    return points;
  }, [result]);

  return (
    <main className="min-h-screen p-4 md:p-8 max-w-5xl mx-auto">
      {/* Header */}
      <div className="text-center mb-8">
        <h1 className="text-3xl md:text-4xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-[#00D4FF] via-[#7B61FF] to-[#FF3366]">
          ShadowProfile Elite
        </h1>
        <p className="text-[#938F99] text-sm mt-2">
          Cyber-Physical Risk Assessment • Zero Telemetry • 100% Local Processing
        </p>
      </div>

      {/* Scan Input */}
      <ScanInput onResult={setResult} />

      {/* Results — progressively revealed */}
      {result && (
        <div className="mt-10 space-y-8">
          {/* Exposure Score + Radar side by side */}
          {result.exposure && (
            <div className="grid md:grid-cols-2 gap-6">
              <ExposureScore
                score={result.exposure.overall}
                breakdown={{
                  professional: result.exposure.professional,
                  financial: result.exposure.financial,
                  political: result.exposure.political,
                  psychological: result.exposure.psychological,
                }}
              />
              <RadarChart exposure={result.exposure} />
            </div>
          )}

          {/* 3D Data Cloud */}
          {dataPoints.length > 0 && <DataCloud dataPoints={dataPoints} />}

          {/* Risk Report */}
          {result.profile && (
            <RiskReport
              archetypes={result.profile.archetypes || []}
              attackVectors={result.adversary?.attack_vectors || []}
              softwareMentioned={result.harvest?.software_mentioned || []}
              vocabularyDensity={result.harvest?.vocabulary_density || 0}
            />
          )}

          {/* Phishing Demo */}
          {result.adversary?.phishing_email && (
            <PhishingDemo
              email={result.adversary.phishing_email}
              attackVectors={result.adversary.attack_vectors || []}
            />
          )}

          {/* Poison Toolkit */}
          <PoisonToolkit />

          {/* Footer */}
          <div className="text-center py-8 border-t border-white/5">
            <p className="text-[#938F99] text-xs">
              ShadowProfile Elite v1.0 — All data processed locally. Zero telemetry. Zero cloud dependencies.
            </p>
            <p className="text-[#938F99]/50 text-[10px] mt-1">
              Built by Varun Meda • Part of the meda-claw Security Stack
            </p>
          </div>
        </div>
      )}

      {/* Empty state */}
      {!result && (
        <div className="mt-16 text-center">
          <div className="text-6xl mb-4">👁️‍🗨️</div>
          <p className="text-[#938F99] text-sm max-w-md mx-auto">
            Enter a public profile URL above to begin your adversarial privacy audit.
            We&apos;ll show you exactly what AI systems can infer about you — and how to fight back.
          </p>
          <div className="mt-8 grid grid-cols-3 gap-4 max-w-lg mx-auto">
            <FeatureCard icon="🕵️" title="Harvest" desc="Deep metadata extraction via Playwright" />
            <FeatureCard icon="🧠" title="Profile" desc="Local LLM inference with Llama 3" />
            <FeatureCard icon="🎯" title="Simulate" desc="AI-crafted spear-phishing demo" />
          </div>
        </div>
      )}
    </main>
  );
}

function FeatureCard({ icon, title, desc }: { icon: string; title: string; desc: string }) {
  return (
    <div className="glass rounded-2xl p-4 text-center">
      <span className="text-2xl">{icon}</span>
      <p className="text-sm font-semibold text-[#E6E1E5] mt-2">{title}</p>
      <p className="text-[10px] text-[#938F99] mt-1">{desc}</p>
    </div>
  );
}
