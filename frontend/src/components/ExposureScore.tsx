"use client";
import { useEffect, useState } from "react";

interface Props {
  score: number;
  breakdown: { professional: number; financial: number; political: number; psychological: number };
}

export default function ExposureScore({ score, breakdown }: Props) {
  const [animatedScore, setAnimatedScore] = useState(0);

  useEffect(() => {
    let frame: number;
    const start = performance.now();
    const duration = 1500;
    const animate = (now: number) => {
      const elapsed = now - start;
      const progress = Math.min(elapsed / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      setAnimatedScore(Math.round(eased * score));
      if (progress < 1) frame = requestAnimationFrame(animate);
    };
    frame = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(frame);
  }, [score]);

  const scoreColor =
    score <= 30 ? "#4ADE80" : score <= 50 ? "#00D4FF" : score <= 75 ? "#FBBF24" : "#FF3366";

  const dimensions = [
    { key: "professional", label: "Professional", icon: "💼", value: breakdown.professional },
    { key: "financial", label: "Financial", icon: "💰", value: breakdown.financial },
    { key: "political", label: "Political", icon: "🏛️", value: breakdown.political },
    { key: "psychological", label: "Psychological", icon: "🧠", value: breakdown.psychological },
  ];

  return (
    <div className="glass rounded-3xl p-8 text-center glow-cyan">
      <h3 className="text-xs font-bold tracking-[0.2em] uppercase text-[#938F99] mb-6">Exposure Score</h3>

      {/* Big score ring */}
      <div className="relative w-48 h-48 mx-auto mb-6">
        <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90">
          <circle cx="50" cy="50" r="42" fill="none" stroke="rgba(255,255,255,0.05)" strokeWidth="6" />
          <circle
            cx="50" cy="50" r="42" fill="none"
            stroke={scoreColor}
            strokeWidth="6"
            strokeLinecap="round"
            strokeDasharray={`${(animatedScore / 100) * 264} 264`}
            style={{ transition: "stroke-dasharray 0.3s" }}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-5xl font-extrabold" style={{ color: scoreColor }}>{animatedScore}</span>
          <span className="text-[#938F99] text-xs mt-1">out of 100</span>
        </div>
      </div>

      <p className="text-sm text-[#CAC4D0] mb-8">
        Your exposure is{" "}
        <span className="font-bold" style={{ color: scoreColor }}>
          {score <= 30 ? "low" : score <= 50 ? "moderate" : score <= 75 ? "high" : "critical"}
        </span>
        {" "}— {score <= 30 ? "minimal public footprint detected" : score <= 50 ? "some data points could be exploited" : score <= 75 ? "significant attack surface visible" : "you are highly vulnerable to AI-powered profiling"}
      </p>

      {/* Dimension breakdown */}
      <div className="space-y-3">
        {dimensions.map((d) => (
          <div key={d.key}>
            <div className="flex justify-between items-center mb-1">
              <span className="text-sm text-[#CAC4D0] flex items-center gap-2">
                <span>{d.icon}</span>{d.label}
              </span>
              <span className="text-sm font-bold" style={{ color: d.value > 60 ? "#FF3366" : d.value > 35 ? "#FBBF24" : "#4ADE80" }}>
                {d.value}
              </span>
            </div>
            <div className="h-1.5 rounded-full bg-[#49454F]/50 overflow-hidden">
              <div
                className="h-full rounded-full transition-all duration-1000"
                style={{
                  width: `${d.value}%`,
                  background: d.value > 60 ? "#FF3366" : d.value > 35 ? "#FBBF24" : "#4ADE80",
                }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
