"use client";
import { Radar, RadarChart as RechartsRadar, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer } from "recharts";

interface Props {
  exposure: { professional: number; financial: number; political: number; psychological: number };
}

export default function RadarChart({ exposure }: Props) {
  const data = [
    { axis: "Professional", value: exposure.professional },
    { axis: "Financial", value: exposure.financial },
    { axis: "Political", value: exposure.political },
    { axis: "Psychological", value: exposure.psychological },
  ];

  return (
    <div className="glass rounded-3xl p-6">
      <div className="flex items-center gap-2.5 mb-4">
        <div className="w-1 h-4 rounded-full bg-[#7B61FF]" />
        <h3 className="text-xs font-bold tracking-[0.15em] uppercase text-[#CAC4D0]">Exposure Radar</h3>
      </div>
      <div style={{ height: 300 }}>
        <ResponsiveContainer width="100%" height="100%">
          <RechartsRadar data={data} cx="50%" cy="50%" outerRadius="75%">
            <PolarGrid stroke="rgba(255,255,255,0.08)" />
            <PolarAngleAxis
              dataKey="axis"
              tick={{ fill: "#CAC4D0", fontSize: 12 }}
            />
            <PolarRadiusAxis
              angle={90}
              domain={[0, 100]}
              tick={{ fill: "#938F99", fontSize: 10 }}
              axisLine={false}
            />
            <Radar
              dataKey="value"
              stroke="#00D4FF"
              fill="#00D4FF"
              fillOpacity={0.2}
              strokeWidth={2}
            />
          </RechartsRadar>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
