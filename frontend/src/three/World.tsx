import { ContactShadows, OrbitControls, useAnimations, useGLTF, useTexture } from "@react-three/drei";
import { Canvas, useFrame } from "@react-three/fiber";
import { Suspense, useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import type { NonVerbal } from "../api";
import { Humanoid } from "./Humanoid";

export const SEATED = new Set(["boardroom", "meeting", "negotiation", "decision_room", "restaurant"]);

const M = (color: string, rough = 0.7, metal = 0.05, emissive?: string, ei = 0) =>
  new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, emissive: emissive || "#000", emissiveIntensity: ei });

function useScreenTexture(kind: "ticker" | "chart" | "city" | "window", seed = 1) {
  return useMemo(() => {
    const c = document.createElement("canvas");
    c.width = 512; c.height = 288;
    const g = c.getContext("2d")!;
    let s = seed * 9301;
    const rnd = () => ((s = (s * 9301 + 49297) % 233280) / 233280);
    if (kind === "city" || kind === "window") {
      const grd = g.createLinearGradient(0, 0, 0, 288);
      grd.addColorStop(0, kind === "city" ? "#0b1220" : "#1b2638"); grd.addColorStop(1, kind === "city" ? "#1a2232" : "#30405a");
      g.fillStyle = grd; g.fillRect(0, 0, 512, 288);
      for (let i = 0; i < 26; i++) {
        const w = 14 + rnd() * 34, h = 60 + rnd() * 200, x = rnd() * 512;
        g.fillStyle = `rgba(${20 + rnd() * 20},${26 + rnd() * 20},${38 + rnd() * 20},1)`; g.fillRect(x, 288 - h, w, h);
        for (let y = 288 - h + 6; y < 284; y += 9) for (let xx = x + 3; xx < x + w - 3; xx += 6)
          if (rnd() > 0.55) { g.fillStyle = rnd() > 0.5 ? "#e8c98a" : "#9fb6d6"; g.globalAlpha = 0.5 + rnd() * 0.5; g.fillRect(xx, y, 2.5, 3.5); g.globalAlpha = 1; }
      }
    } else {
      g.fillStyle = "#06090d"; g.fillRect(0, 0, 512, 288);
      if (kind === "ticker") {
        g.font = "bold 22px monospace";
        const sy = ["THYAO", "ASELS", "GARAN", "AKBNK", "KCHOL", "SASA", "BIMAS", "TUPRS", "F_XU030", "USDTRY"];
        sy.forEach((n, i) => {
          const up = rnd() > 0.45; g.fillStyle = "#9aa6b5"; g.fillText(n, 14, 30 + i * 26);
          g.fillStyle = up ? "#5fd08f" : "#e06565"; g.fillText((up ? "+" : "-") + (rnd() * 4).toFixed(2) + "%", 190, 30 + i * 26);
          g.fillStyle = "#d8dee6"; g.fillText((10 + rnd() * 300).toFixed(2), 330, 30 + i * 26);
        });
      } else {
        g.strokeStyle = "#1c2633"; for (let i = 0; i < 8; i++) { g.beginPath(); g.moveTo(0, i * 36); g.lineTo(512, i * 36); g.stroke(); }
        g.strokeStyle = "#e2c98f"; g.lineWidth = 3; g.beginPath(); let y = 160;
        for (let x = 0; x <= 512; x += 8) { y += (rnd() - 0.5) * 22; y = Math.max(30, Math.min(260, y)); x ? g.lineTo(x, y) : g.moveTo(x, y); } g.stroke();
        for (let i = 0; i < 22; i++) { const h = rnd() * 70; g.fillStyle = rnd() > 0.5 ? "#3d7a5a" : "#7a3d3d"; g.fillRect(10 + i * 23, 288 - h, 14, h); }
      }
    }
    const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; return tex;
  }, [kind, seed]);
}

function Screen({ pos, rot = [0, 0, 0], size = [1.6, 0.9], kind = "chart", seed = 1, intensity = 1.2 }: any) {
  const tex = useScreenTexture(kind, seed);
  return (
    <group position={pos} rotation={rot}>
      <mesh><boxGeometry args={[size[0] + 0.05, size[1] + 0.05, 0.04]} /><meshStandardMaterial color="#0a0a0b" metalness={0.6} roughness={0.3} /></mesh>
      <mesh position={[0, 0, 0.022]}><planeGeometry args={size} /><meshStandardMaterial map={tex} emissiveMap={tex} emissive="#ffffff" emissiveIntensity={intensity} toneMapped={false} /></mesh>
    </group>
  );
}

function Chair({ pos, rot = 0, color = "#1d1f24" }: { pos: [number, number, number]; rot?: number; color?: string }) {
  const m = M(color, 0.5, 0.2);
  return (
    <group position={pos} rotation={[0, rot, 0]}>
      <mesh position={[0, 0.47, 0]} material={m}><boxGeometry args={[0.52, 0.08, 0.5]} /></mesh>
      <mesh position={[0, 0.85, -0.24]} rotation={[-0.08, 0, 0]} material={m}><boxGeometry args={[0.5, 0.7, 0.07]} /></mesh>
      <mesh position={[0, 0.22, 0]} material={M("#8d949e", 0.25, 0.9)}><cylinderGeometry args={[0.03, 0.03, 0.44, 10]} /></mesh>
      <mesh position={[0, 0.02, 0]} material={M("#8d949e", 0.25, 0.9)}><cylinderGeometry args={[0.28, 0.28, 0.03, 18]} /></mesh>
    </group>
  );
}

function Silhouette({ pos, h = 1.75, c = "#1a1d22" }: { pos: [number, number, number]; h?: number; c?: string }) {
  const m = M(c, 0.9);
  return (
    <group position={pos}>
      <mesh position={[0, h * 0.42, 0]} material={m}><capsuleGeometry args={[0.18, h * 0.42, 6, 10]} /></mesh>
      <mesh position={[0, h * 0.9, 0]} material={m}><sphereGeometry args={[0.11, 14, 12]} /></mesh>
    </group>
  );
}

function Room({ w = 10, d = 10, h = 3.2, floor = "#2a2c30", wall = "#1c1e22", ceilingLights = true, warm = false }: any) {
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow><planeGeometry args={[w, d]} /><meshStandardMaterial color={floor} roughness={0.55} metalness={0.1} /></mesh>
      <mesh position={[0, h, 0]} rotation={[Math.PI / 2, 0, 0]}><planeGeometry args={[w, d]} /><meshStandardMaterial color="#121316" /></mesh>
      <mesh position={[0, h / 2, -d / 2]}><planeGeometry args={[w, h]} /><meshStandardMaterial color={wall} roughness={0.85} /></mesh>
      <mesh position={[-w / 2, h / 2, 0]} rotation={[0, Math.PI / 2, 0]}><planeGeometry args={[d, h]} /><meshStandardMaterial color={wall} roughness={0.85} /></mesh>
      <mesh position={[w / 2, h / 2, 0]} rotation={[0, -Math.PI / 2, 0]}><planeGeometry args={[d, h]} /><meshStandardMaterial color={wall} roughness={0.85} /></mesh>
      {ceilingLights && [-2, 0, 2].map((x) => (
        <mesh key={x} position={[x, h - 0.02, -0.5]} rotation={[Math.PI / 2, 0, 0]}>
          <planeGeometry args={[1.2, 0.18]} /><meshStandardMaterial color="#fff" emissive={warm ? "#ffd9a0" : "#e8eefc"} emissiveIntensity={2} toneMapped={false} />
        </mesh>
      ))}
    </group>
  );
}

function Flicker({ pos, color = "#ffb466", base = 1.2 }: { pos: [number, number, number]; color?: string; base?: number }) {
  const l = useRef<THREE.PointLight>(null!);
  useFrame(({ clock }) => { l.current.intensity = base + Math.sin(clock.elapsedTime * 13) * 0.08 + Math.sin(clock.elapsedTime * 7.3) * 0.06; });
  return <pointLight ref={l} position={pos} color={color} distance={4} decay={2} />;
}

function Env({ env }: { env: string }) {
  const wood = M("#3a2a20", 0.45, 0.05), steel = M("#9aa3ae", 0.3, 0.85), glass = M("#9fb3c8", 0.05, 0.1);
  glass.transparent = true; glass.opacity = 0.18;
  switch (env) {
    case "boardroom":
      return (<group>
        <Room w={11} d={10} wall="#17191d" floor="#24201c" />
        <mesh position={[0, 0.74, 0.62]} material={M("#15120f", 0.3, 0.1)}><boxGeometry args={[4.8, 0.06, 1.25]} /></mesh>
        <mesh position={[0, 0.37, 0.62]} material={steel}><boxGeometry args={[3.6, 0.72, 0.3]} /></mesh>
        {[-1.7, 1.7].map((x) => <group key={x}><Chair pos={[x, 0, -0.08]} /><Silhouette pos={[x, 0.18, -0.02]} h={1.3} c="#1b1e24" /></group>)}
        <Screen pos={[0, 1.6, -4.9]} size={[3.6, 1.6]} kind="city" seed={3} intensity={0.9} />
        <Screen pos={[-5.45, 1.6, -1]} rot={[0, Math.PI / 2, 0]} size={[2, 1.1]} kind="chart" seed={5} />
      </group>);
    case "meeting": case "negotiation": case "decision_room":
      return (<group>
        <Room w={8} d={8} wall={env === "decision_room" ? "#121418" : "#1b1d21"} floor="#26282c" />
        <mesh position={[0, 0.74, 0.55]} material={M(env === "negotiation" ? "#2b1f17" : "#141618", 0.35, 0.15)}><boxGeometry args={[1.8, 0.05, 1.1]} /></mesh>
        <mesh position={[0, 0.37, 0.55]} material={steel}><cylinderGeometry args={[0.06, 0.2, 0.72, 16]} /></mesh>
        {env === "decision_room" && [[-1.9, 1.7, -3.9, 0, 4], [0, 1.7, -3.9, 0, 6], [1.9, 1.7, -3.9, 0, 8], [-3.9, 1.6, -1.5, Math.PI / 2, 9]].map(([x, y, z, r, s], i) =>
          <Screen key={i} pos={[x, y, z]} rot={[0, r, 0]} size={[1.7, 0.95]} kind={i % 2 ? "ticker" : "chart"} seed={s} />)}
        {env !== "decision_room" && <Screen pos={[0, 1.65, -3.9]} size={[2.6, 1.2]} kind="window" seed={2} intensity={0.8} />}
        <mesh position={[0.5, 0.79, 0.45]} material={M("#e6e3dc", 0.6)}><boxGeometry args={[0.3, 0.005, 0.22]} /></mesh>
        <mesh position={[-0.5, 0.83, 0.6]} material={glass}><cylinderGeometry args={[0.035, 0.03, 0.12, 14]} /></mesh>
      </group>);
    case "restaurant":
      return (<group>
        <Room w={12} d={12} wall="#2a1c16" floor="#1d1511" warm ceilingLights={false} />
        <mesh position={[0, 0.74, 0.55]}><cylinderGeometry args={[0.62, 0.62, 0.04, 40]} /><meshStandardMaterial color="#efece6" roughness={0.9} /></mesh>
        <mesh position={[0, 0.37, 0.55]} material={wood}><cylinderGeometry args={[0.08, 0.25, 0.72, 16]} /></mesh>
        <mesh position={[0, 0.82, 0.55]}><cylinderGeometry args={[0.018, 0.018, 0.12, 10]} /><meshStandardMaterial color="#f5ead6" emissive="#ffb466" emissiveIntensity={0.6} /></mesh>
        <Flicker pos={[0, 0.95, 0.55]} />
        {[[-0.25, 0.3], [0.25, 0.8]].map(([x, z], i) => <mesh key={i} position={[x, 0.85, z]} material={glass}><cylinderGeometry args={[0.035, 0.02, 0.18, 14]} /></mesh>)}
        {[[-3, -2.5], [3, -2.8], [-3.6, 2], [3.4, 1.8]].map(([x, z], i) => <group key={i}>
          <mesh position={[x, 0.74, z]}><cylinderGeometry args={[0.55, 0.55, 0.04, 30]} /><meshStandardMaterial color="#e9e5dc" roughness={0.9} /></mesh>
          <Flicker pos={[x, 0.95, z]} base={0.7} />
          <Silhouette pos={[x - 0.6, 0, z]} h={1.25} c="#24180f" /><Silhouette pos={[x + 0.6, 0, z]} h={1.25} c="#1f1612" />
        </group>)}
        <Screen pos={[0, 1.7, -5.9]} size={[5, 2.2]} kind="city" seed={11} intensity={0.55} />
      </group>);
    case "trading_floor":
      return (<group>
        <Room w={16} d={14} wall="#14161a" floor="#1e2024" />
        {[-3, 0, 3].map((z, row) => [-4.5, -1.5, 1.5, 4.5].map((x, i) => (
          <group key={`${row}-${i}`} position={[x, 0, z - 2]}>
            <mesh position={[0, 0.72, 0]} material={M("#18191c", 0.4, 0.3)}><boxGeometry args={[2.6, 0.04, 0.9]} /></mesh>
            {[-0.85, 0, 0.85].map((sx, j) => <Screen key={j} pos={[sx, 1.12, -0.25]} rot={[-0.08, 0, 0]} size={[0.78, 0.44]} kind={(i + j) % 2 ? "ticker" : "chart"} seed={row * 10 + i * 3 + j} intensity={1} />)}
            {(row + i) % 2 === 0 && <Silhouette pos={[0.4, 0, 0.6]} h={1.7} />}
          </group>
        )))}
        <Screen pos={[0, 2.4, -6.9]} size={[8, 1.1]} kind="ticker" seed={42} intensity={1.3} />
        <mesh position={[0, 0.72, 0.15]} material={M("#18191c", 0.4, 0.3)}><boxGeometry args={[2.2, 0.04, 0.8]} /></mesh>
        <Screen pos={[-0.55, 1.1, -0.05]} rot={[-0.08, 0.15, 0]} size={[0.78, 0.44]} kind="ticker" seed={77} />
        <Screen pos={[0.55, 1.1, -0.05]} rot={[-0.08, -0.15, 0]} size={[0.78, 0.44]} kind="chart" seed={78} />
      </group>);
    case "networking": case "social":
      return (<group>
        <Room w={14} d={12} wall="#1a171d" floor="#1c1a1f" warm />
        <mesh position={[-4, 0.55, -3.5]} material={M("#2a2018", 0.4, 0.2)}><boxGeometry args={[4, 1.1, 0.7]} /></mesh>
        {Array.from({ length: 14 }).map((_, i) => <mesh key={i} position={[-5.6 + i * 0.25, 1.35, -3.7]}><cylinderGeometry args={[0.04, 0.04, 0.3, 8]} /><meshStandardMaterial color={["#3b5a3b", "#6b4a2a", "#8a7a5a"][i % 3]} metalness={0.3} roughness={0.2} /></mesh>)}
        {[[-1.2, 0.9], [1.4, 1.2], [2.6, -1.8], [-2.5, -1.2]].map(([x, z], i) => <group key={i} position={[x, 0, z]}>
          <mesh position={[0, 1.05, 0]} material={M("#e9e5dc", 0.8)}><cylinderGeometry args={[0.3, 0.3, 0.03, 24]} /></mesh>
          <mesh position={[0, 0.52, 0]} material={steel}><cylinderGeometry args={[0.025, 0.025, 1.04, 8]} /></mesh>
        </group>)}
        {[[-3, -2], [-2.4, -2.4], [3, -2.2], [3.6, -1.6], [-4.4, 0.4], [4.2, 0.6], [1.2, -3.2], [0.6, -3.4]].map(([x, z], i) => <Silhouette key={i} pos={[x, 0, z]} h={1.65 + (i % 3) * 0.08} c={i % 2 ? "#221d26" : "#1a1c22"} />)}
        {Array.from({ length: 18 }).map((_, i) => <mesh key={i} position={[-6 + i * 0.7, 2.9 - Math.sin(i * 0.7) * 0.15, -2]}><sphereGeometry args={[0.03, 8, 8]} /><meshStandardMaterial emissive="#ffd9a0" emissiveIntensity={3} color="#fff" toneMapped={false} /></mesh>)}
        <Screen pos={[2, 1.8, -5.9]} size={[3.4, 1.6]} kind="chart" seed={13} intensity={0.7} />
      </group>);
    case "workplace":
      return (<group>
        <Room w={12} d={10} wall="#1d2024" floor="#2a2d31" />
        {[[-3, -2], [3, -2], [-3, 2.5], [3, 2.5]].map(([x, z], i) => <group key={i} position={[x, 0, z]}>
          <mesh position={[0, 0.72, 0]} material={M("#d8d5cf", 0.6)}><boxGeometry args={[1.6, 0.04, 0.8]} /></mesh>
          <mesh position={[0, 0.95, -0.42]} material={M("#3a3f47", 0.8)}><boxGeometry args={[1.6, 0.5, 0.04]} /></mesh>
          <Screen pos={[0, 1.05, -0.25]} size={[0.6, 0.34]} kind="chart" seed={i + 20} />
        </group>)}
        <mesh position={[0, 1.4, -4.98]} material={glass}><boxGeometry args={[6, 2.6, 0.02]} /></mesh>
        <mesh position={[-5.2, 0.5, -4.2]}><cylinderGeometry args={[0.22, 0.18, 0.5, 14]} /><meshStandardMaterial color="#3a332b" /></mesh>
        <mesh position={[-5.2, 1.0, -4.2]}><sphereGeometry args={[0.45, 14, 12]} /><meshStandardMaterial color="#2f4a32" roughness={0.9} /></mesh>
        <Silhouette pos={[3.4, 0, -3]} />
      </group>);
    case "street": case "public":
      return (<group>
        <mesh rotation={[-Math.PI / 2, 0, 0]}><planeGeometry args={[40, 40]} /><meshStandardMaterial color="#151619" roughness={0.95} /></mesh>
        <mesh position={[0, 0.07, -2.4]} material={M("#2a2b2e", 0.9)}><boxGeometry args={[40, 0.14, 2.6]} /></mesh>
        {Array.from({ length: 9 }).map((_, i) => <mesh key={i} position={[-12 + i * 3, 0.005, 1.8]} rotation={[-Math.PI / 2, 0, 0]}><planeGeometry args={[1.4, 0.12]} /><meshStandardMaterial color="#c9c3a8" /></mesh>)}
        {[-9, -4.5, 0, 4.5, 9].map((x, i) => <group key={i} position={[x, 0, -6]}>
          <mesh position={[0, 4 + (i % 2), 0]} material={M(["#2a2420", "#22252a", "#2c2a26"][i % 3], 0.95)}><boxGeometry args={[4.4, 8 + (i % 2) * 2, 4]} /></mesh>
          {Array.from({ length: 12 }).map((_, j) => <mesh key={j} position={[-1.5 + (j % 4), 1.6 + Math.floor(j / 4) * 1.6, 2.01]}><planeGeometry args={[0.6, 0.8]} />
            <meshStandardMaterial color="#111" emissive={(i + j) % 3 ? "#ffcf8a" : "#0d0d0d"} emissiveIntensity={(i + j) % 3 ? 0.9 : 0} toneMapped={false} /></mesh>)}
        </group>)}
        {[-5, 5].map((x) => <group key={x} position={[x, 0, -1.4]}>
          <mesh position={[0, 2, 0]} material={M("#2a2d31", 0.4, 0.7)}><cylinderGeometry args={[0.05, 0.07, 4, 10]} /></mesh>
          <mesh position={[0, 4, 0.3]}><boxGeometry args={[0.2, 0.08, 0.5]} /><meshStandardMaterial emissive="#ffd6a0" emissiveIntensity={3} color="#fff" toneMapped={false} /></mesh>
          <pointLight position={[0, 3.8, 0.4]} color="#ffcf9a" intensity={18} distance={12} decay={2} />
        </group>)}
        {[[2.2, 0.6, 0x3a3d44], [-3.2, 0.9, 0x2a1f1f]].map(([x, z, c], i) => <group key={i} position={[x as number, 0, z as number]} rotation={[0, Math.PI / 2, 0]}>
          <mesh position={[0, 0.55, 0]}><boxGeometry args={[1.8, 0.6, 4.2]} /><meshStandardMaterial color={c as number} metalness={0.6} roughness={0.35} /></mesh>
          <mesh position={[0, 1.05, -0.2]}><boxGeometry args={[1.6, 0.5, 2.2]} /><meshStandardMaterial color="#0d1014" metalness={0.5} roughness={0.15} /></mesh>
          {[-1.4, 1.4].map((zz) => [-0.9, 0.9].map((xx) => <mesh key={`${zz}${xx}`} position={[xx, 0.32, zz]} rotation={[0, 0, Math.PI / 2]}><cylinderGeometry args={[0.32, 0.32, 0.2, 18]} /><meshStandardMaterial color="#0b0b0b" /></mesh>))}
        </group>)}
        {env === "public" && [[-2, -1.6], [2.4, -1.8], [-3.5, 0.5], [3.8, -0.2]].map(([x, z], i) => <Silhouette key={i} pos={[x, 0, z]} />)}
      </group>);
    case "home": default:
      return (<group>
        <Room w={6} d={8} wall="#24221f" floor="#2a241e" warm ceilingLights={false} />
        <mesh position={[0, 1.1, -1.05]} material={M("#3a2f26", 0.6)}><boxGeometry args={[1.25, 2.3, 0.12]} /></mesh>
        <mesh position={[0, 1.05, -1.09]}><planeGeometry args={[1.0, 2.1]} /><meshStandardMaterial color="#1a1410" emissive="#ffb070" emissiveIntensity={0.35} /></mesh>
        <pointLight position={[0, 1.8, -2]} color="#ffb070" intensity={6} distance={6} />
        <mesh position={[0.82, 1.05, -0.75]} rotation={[0, -1.1, 0]} material={M("#4a3a2c", 0.5)}><boxGeometry args={[0.9, 2.1, 0.05]} /></mesh>
        <mesh position={[-2.2, 1.6, -3.95]}><planeGeometry args={[0.8, 0.6]} /><meshStandardMaterial color="#6b5a46" /></mesh>
      </group>);
  }
}

function Backdrop({ url }: { url: string }) {
  const tex = useTexture(url);
  tex.colorSpace = THREE.SRGBColorSpace;
  return <mesh position={[0, 2.2, -5.5]}><planeGeometry args={[12, 6.75]} /><meshBasicMaterial map={tex} toneMapped={false} /></mesh>;
}

function GLBCharacter({ url, seated }: { url: string; seated: boolean }) {
  const { scene, animations } = useGLTF(url);
  const ref = useRef<THREE.Group>(null!);
  const { actions, names } = useAnimations(animations, ref);
  useEffect(() => { if (names[0]) actions[names[0]]?.reset().fadeIn(0.4).play(); }, [names, actions]);
  const box = useMemo(() => new THREE.Box3().setFromObject(scene), [scene]);
  const h = box.max.y - box.min.y || 1.7;
  const s = 1.72 / h;
  return <group ref={ref} position={[0, seated ? -0.35 : 0, 0]} scale={s}><primitive object={scene} /></group>;
}

export function World({ env, look, gender, nonverbal, speaking, stress, glbUrl, backdropUrl, envGlbUrl, hideNpc = false }: {
  env: string; look: { skin: string; hair: string; outfit: string }; gender: "m" | "f"; nonverbal: NonVerbal; speaking: boolean; stress: number;
  glbUrl?: string; backdropUrl?: string; envGlbUrl?: string; hideNpc?: boolean;
}) {
  const seated = SEATED.has(env);
  const night = env === "street" || env === "public";
  const eye = seated ? 1.18 : 1.62;
  return (
    <Canvas shadows dpr={[1, 2]} camera={{ position: [0, eye, seated ? 1.95 : 2.15], fov: 42 }} gl={{ antialias: true }}>
      <color attach="background" args={[night ? "#05070b" : "#0a0b0d"]} />
      <fog attach="fog" args={[night ? "#05070b" : "#0a0b0d", 7, night ? 24 : 18]} />
      <hemisphereLight args={[night ? "#506080" : "#cfd8e6", "#1a1410", night ? 0.25 : 0.55]} />
      <directionalLight position={[2.5, 4, 3]} intensity={night ? 0.5 : 1.4} castShadow shadow-mapSize={[1024, 1024]} color={night ? "#9fb0d0" : "#fff3e6"} />
      <spotLight position={[0, 3, 2.4]} angle={0.55} penumbra={0.8} intensity={night ? 14 : 10} color="#ffe8d0" target-position={[0, 1.2, 0]} />
      <pointLight position={[-2, 1.6, 1]} intensity={1.2} color="#7fa6d9" distance={6} />
      <Suspense fallback={null}>
        {envGlbUrl ? <EnvGLB url={envGlbUrl} /> : <Env env={env} />}
        {backdropUrl && <Backdrop url={backdropUrl} />}
        {!hideNpc && (glbUrl ? <GLBCharacter url={glbUrl} seated={seated} />
          : <Humanoid look={look} gender={gender} nonverbal={nonverbal} speaking={speaking} seated={seated} stress={stress} />)}
        {!hideNpc && seated && env !== "restaurant" && <Chair pos={[0, 0, -0.08]} />}
        {!hideNpc && seated && env === "restaurant" && <Chair pos={[0, 0, -0.08]} color="#3a2a20" />}
      </Suspense>
      <ContactShadows position={[0, 0.005, 0]} opacity={0.55} scale={6} blur={2.4} far={2} />
      <OrbitControls target={[0, seated ? 1.05 : 1.5, 0]} enablePan={false} minDistance={1.1} maxDistance={7} maxPolarAngle={Math.PI * 0.58} minPolarAngle={Math.PI * 0.25} />
    </Canvas>
  );
}

function EnvGLB({ url }: { url: string }) {
  const { scene } = useGLTF(url);
  return <primitive object={scene} />;
}
