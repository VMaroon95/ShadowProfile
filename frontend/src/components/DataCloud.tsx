"use client";
import { Canvas } from "@react-three/fiber";
import { OrbitControls, Float, Text } from "@react-three/drei";
import { useState, useRef, useMemo } from "react";
import * as THREE from "three";

interface DataPointData {
  label: string;
  category: string;
  risk: number; // 0-1
}

function riskColor(risk: number): string {
  if (risk < 0.3) return "#4ADE80";
  if (risk < 0.6) return "#FBBF24";
  return "#FF3366";
}

function DataPoint({ position, data }: { position: [number, number, number]; data: DataPointData }) {
  const [hovered, setHovered] = useState(false);
  const color = riskColor(data.risk);

  return (
    <Float speed={0.8 + data.risk} rotationIntensity={0.3}>
      <group position={position}>
        <mesh
          onPointerOver={() => setHovered(true)}
          onPointerOut={() => setHovered(false)}
        >
          <sphereGeometry args={[0.04 + data.risk * 0.06, 16, 16]} />
          <meshStandardMaterial
            color={color}
            emissive={color}
            emissiveIntensity={hovered ? 1.5 : 0.5}
            transparent
            opacity={hovered ? 1 : 0.75}
          />
        </mesh>
        {hovered && (
          <Text
            position={[0, 0.15, 0]}
            fontSize={0.06}
            color="white"
            anchorX="center"
            anchorY="bottom"
            outlineWidth={0.003}
            outlineColor="#000"
          >
            {data.label} ({Math.round(data.risk * 100)}%)
          </Text>
        )}
      </group>
    </Float>
  );
}

function ParticleField() {
  const count = 200;
  const positions = useMemo(() => {
    const arr = new Float32Array(count * 3);
    for (let i = 0; i < count * 3; i++) arr[i] = (Math.random() - 0.5) * 6;
    return arr;
  }, []);

  return (
    <points>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" args={[positions, 3]} />
      </bufferGeometry>
      <pointsMaterial size={0.008} color="#00D4FF" transparent opacity={0.3} />
    </points>
  );
}

interface Props {
  dataPoints: DataPointData[];
}

export default function DataCloud({ dataPoints }: Props) {
  const positions = useMemo(() => {
    const categoryOffsets: Record<string, [number, number, number]> = {
      professional: [-0.8, 0.5, 0],
      personal: [0.8, 0.5, 0],
      financial: [-0.8, -0.5, 0],
      technical: [0.8, -0.5, 0],
      political: [0, 0, 0.8],
      default: [0, 0, 0],
    };

    return dataPoints.map((dp) => {
      const offset = categoryOffsets[dp.category] || categoryOffsets.default;
      return [
        offset[0] + (Math.random() - 0.5) * 0.8,
        offset[1] + (Math.random() - 0.5) * 0.8,
        offset[2] + (Math.random() - 0.5) * 0.8,
      ] as [number, number, number];
    });
  }, [dataPoints]);

  return (
    <div className="glass rounded-3xl overflow-hidden" style={{ height: "400px" }}>
      <div className="flex items-center gap-2.5 p-4 border-b border-white/5">
        <div className="w-1 h-4 rounded-full bg-[#00D4FF]" />
        <h3 className="text-xs font-bold tracking-[0.15em] uppercase text-[#CAC4D0]">3D Data Cloud</h3>
        <div className="ml-auto flex gap-3 text-[10px] text-[#938F99]">
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-[#4ADE80]" />Low Risk</span>
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-[#FBBF24]" />Medium</span>
          <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-[#FF3366]" />High Risk</span>
        </div>
      </div>
      <Canvas camera={{ position: [0, 0, 2.5], fov: 50 }}>
        <ambientLight intensity={0.3} />
        <pointLight position={[5, 5, 5]} intensity={0.8} />
        <ParticleField />
        {dataPoints.map((dp, i) => (
          <DataPoint key={i} position={positions[i]} data={dp} />
        ))}
        <OrbitControls enableZoom={true} autoRotate autoRotateSpeed={0.5} />
      </Canvas>
    </div>
  );
}
