import { useFrame } from "@react-three/fiber";
import { useMemo, useRef } from "react";
import * as THREE from "three";
import type { NonVerbal } from "../api";

/** Procedural, animated character whose face and body are driven by the NPC's non-verbal channels.
 *  Expression → brows / mouth / eyes;  posture → spine & arms;  gaze → head & eyes;  gesture → arm motion. */

type Expr = { brow: number; browTilt: number; curve: number; asym: number; open: number; eye: number };
const EXPR: Record<string, Expr> = {
  neutral: { brow: 0, browTilt: 0, curve: 0, asym: 0, open: 0, eye: 1 },
  smile: { brow: 0.006, browTilt: 0, curve: 0.016, asym: 0, open: 0.002, eye: 0.85 },
  smirk: { brow: 0, browTilt: 0.05, curve: 0.006, asym: 0.012, open: 0, eye: 0.95 },
  frown: { brow: -0.006, browTilt: 0.3, curve: -0.01, asym: 0, open: 0, eye: 0.9 },
  anger: { brow: -0.012, browTilt: 0.5, curve: -0.008, asym: 0, open: 0.004, eye: 1.08 },
  fear: { brow: 0.014, browTilt: -0.35, curve: -0.006, asym: 0, open: 0.008, eye: 1.25 },
  contempt: { brow: 0.002, browTilt: 0.12, curve: 0, asym: 0.016, open: 0, eye: 0.88 },
  surprise: { brow: 0.02, browTilt: -0.1, curve: 0, asym: 0, open: 0.016, eye: 1.3 },
  sad: { brow: 0.008, browTilt: -0.42, curve: -0.014, asym: 0, open: 0, eye: 0.82 },
};

type ArmPose = { sx: number; sz: number; ex: number; ey: number; ez: number };
type Pose = { spine: number; yaw: number; shoulderUp: number; l: ArmPose; r: ArmPose };
const A = (sx: number, sz: number, ex: number, ey = 0, ez = 0): ArmPose => ({ sx, sz, ex, ey, ez });

function poseFor(nv: NonVerbal, seated: boolean): Pose {
  const base: Pose = seated
    ? { spine: 0.05, yaw: 0, shoulderUp: 0, l: A(-0.55, 0.08, -1.05), r: A(-0.55, -0.08, -1.05) }
    : { spine: 0, yaw: 0, shoulderUp: 0, l: A(0.02, 0.1, -0.18), r: A(0.02, -0.1, -0.18) };
  const p: Pose = JSON.parse(JSON.stringify(base));
  switch (nv.posture) {
    case "lean_in": p.spine = 0.24; break;
    case "lean_back": p.spine = -0.14; break;
    case "turn_away": p.yaw = 0.55; break;
    case "closed": p.shoulderUp = 0.02; p.l = A(-0.35, -0.12, -1.25, 0.5); p.r = A(-0.35, 0.12, -1.25, -0.5); break;
    case "arms_crossed": p.l = A(-0.42, -0.05, -1.95, 1.15); p.r = A(-0.38, 0.05, -1.85, -1.15); break;
    case "hands_on_hips": p.l = A(0.15, 0.62, -0.3, 0, -1.7); p.r = A(0.15, -0.62, -0.3, 0, 1.7); break;
  }
  switch (nv.gesture) {
    case "point": p.r = A(-1.42, -0.05, -0.05); break;
    case "palm_up": p.l = A(-0.55, 0.22, -1.1, 0, 0.35); p.r = A(-0.55, -0.22, -1.1, 0, -0.35); break;
    case "shrug": p.shoulderUp = 0.045; p.l = A(-0.35, 0.35, -1.25, 0, 0.6); p.r = A(-0.35, -0.35, -1.25, 0, -0.6); break;
    case "wave_off": p.r = A(-0.7, -0.35, -1.35, -0.3); break;
    case "steeple": p.l = A(-0.5, -0.1, -1.55, 0.62); p.r = A(-0.5, 0.1, -1.55, -0.62); break;
  }
  return p;
}

function mouthGeometry(curve: number, asym: number) {
  const w = 0.034;
  const c = new THREE.QuadraticBezierCurve3(
    new THREE.Vector3(-w, curve + asym * 0.2, 0),
    new THREE.Vector3(0, -curve, 0.006),
    new THREE.Vector3(w, curve + asym, 0),
  );
  return new THREE.TubeGeometry(c, 16, 0.0042, 6, false);
}

export function Humanoid({ look, gender, nonverbal, speaking, seated, stress = 0.3, position = [0, 0, 0] as [number, number, number] }: {
  look: { skin: string; hair: string; outfit: string }; gender: "m" | "f"; nonverbal: NonVerbal; speaking: boolean; seated: boolean;
  stress?: number; position?: [number, number, number];
}) {
  const root = useRef<THREE.Group>(null!);
  const spine = useRef<THREE.Group>(null!);
  const torso = useRef<THREE.Mesh>(null!);
  const shoulders = useRef<THREE.Group>(null!);
  const head = useRef<THREE.Group>(null!);
  const eyes = useRef<THREE.Group[]>([]);
  const irises = useRef<THREE.Mesh[]>([]);
  const brows = useRef<THREE.Mesh[]>([]);
  const mouth = useRef<THREE.Mesh>(null!);
  const mouthIn = useRef<THREE.Mesh>(null!);
  const arms = { l: useRef<THREE.Group>(null!), r: useRef<THREE.Group>(null!) };
  const elbows = { l: useRef<THREE.Group>(null!), r: useRef<THREE.Group>(null!) };
  const cur = useRef<Expr>({ ...EXPR.neutral });
  const curPose = useRef<Pose>(poseFor(nonverbal, seated));
  const lastGeo = useRef({ curve: 99, asym: 99 });
  const blink = useRef({ next: 2, t: 0 });

  const mats = useMemo(() => ({
    skin: new THREE.MeshStandardMaterial({ color: look.skin, roughness: 0.62, metalness: 0.02 }),
    hair: new THREE.MeshStandardMaterial({ color: look.hair, roughness: 0.85 }),
    suit: new THREE.MeshStandardMaterial({ color: look.outfit, roughness: 0.55, metalness: 0.08 }),
    shirt: new THREE.MeshStandardMaterial({ color: "#e8e6e1", roughness: 0.7 }),
    trousers: new THREE.MeshStandardMaterial({ color: "#16191e", roughness: 0.6 }),
    shoe: new THREE.MeshStandardMaterial({ color: "#0b0b0c", roughness: 0.3, metalness: 0.2 }),
    eyeW: new THREE.MeshStandardMaterial({ color: "#f3f1ee", roughness: 0.3 }),
    iris: new THREE.MeshStandardMaterial({ color: "#2a1d14", roughness: 0.2 }),
    lip: new THREE.MeshStandardMaterial({ color: new THREE.Color(look.skin).multiplyScalar(0.62), roughness: 0.5 }),
    dark: new THREE.MeshStandardMaterial({ color: "#2a0f10", roughness: 0.9 }),
    tie: new THREE.MeshStandardMaterial({ color: "#3b2f4a", roughness: 0.5 }),
  }), [look.skin, look.hair, look.outfit]);

  const f = gender === "f";
  const sw = f ? 0.17 : 0.205; // shoulder half width
  const hipY = seated ? 0.5 : 0.95;

  useFrame((state, dt) => {
    const t = state.clock.elapsedTime;
    const k = Math.min(1, dt * 5);
    // expression
    const tgt = EXPR[nonverbal.expression] || EXPR.neutral;
    const e = cur.current;
    (Object.keys(e) as (keyof Expr)[]).forEach((key) => { e[key] += (tgt[key] - e[key]) * k; });
    if (Math.abs(lastGeo.current.curve - e.curve) > 0.0008 || Math.abs(lastGeo.current.asym - e.asym) > 0.0008) {
      mouth.current.geometry.dispose();
      mouth.current.geometry = mouthGeometry(e.curve, e.asym);
      lastGeo.current = { curve: e.curve, asym: e.asym };
    }
    const talk = speaking ? (Math.sin(t * 17) * 0.5 + 0.5) * (0.6 + 0.4 * Math.sin(t * 5.3)) * 0.016 : 0;
    const open = Math.max(0.0005, e.open + talk);
    mouthIn.current.scale.set(1, open / 0.01, 1);
    mouth.current.position.y = -0.058 + open * 0.3;
    brows.current.forEach((b, i) => {
      const side = i === 0 ? -1 : 1;
      b.position.y = 0.045 + e.brow;
      b.rotation.z = side * e.browTilt * 0.6;
    });
    // blink
    const bl = blink.current;
    bl.t += dt;
    let lid = e.eye;
    if (bl.t > bl.next) {
      const p = (bl.t - bl.next) / 0.14;
      lid = p < 1 ? e.eye * Math.abs(1 - 2 * p) + 0.05 : e.eye;
      if (p >= 1) { bl.t = 0; bl.next = nonverbal.gaze === "stare" ? 5 + Math.random() * 3 : 2 + Math.random() * 3.5; }
    }
    eyes.current.forEach((g) => g && (g.scale.y = Math.max(0.08, lid)));
    // gaze
    let yaw = 0, pitch = 0, eyeX = 0, eyeY = 0;
    if (nonverbal.gaze === "avert") { yaw = 0.32; pitch = 0.14; eyeX = 0.006; eyeY = -0.004; }
    if (nonverbal.gaze === "scan") { yaw = Math.sin(t * 0.7) * 0.45; eyeX = Math.sin(t * 0.7 + 0.4) * 0.006; }
    if (nonverbal.gaze === "stare") { pitch = -0.04; }
    if (nonverbal.gesture === "nod") pitch += Math.sin(t * 6) * 0.12 * (Math.sin(t * 0.9) > -0.2 ? 1 : 0);
    if (nonverbal.gesture === "shake") yaw += Math.sin(t * 7) * 0.16 * (Math.sin(t * 0.9) > -0.2 ? 1 : 0);
    const hd = head.current;
    hd.rotation.y += (yaw - hd.rotation.y) * k;
    hd.rotation.x += (pitch - hd.rotation.x) * k;
    hd.rotation.z = Math.sin(t * 0.6) * 0.02 + (nonverbal.expression === "contempt" ? 0.08 : 0);
    irises.current.forEach((ir) => { if (ir) { ir.position.x = eyeX; ir.position.y = eyeY; } });
    // body pose
    const P = poseFor(nonverbal, seated);
    const c = curPose.current;
    c.spine += (P.spine - c.spine) * k;
    c.yaw += (P.yaw - c.yaw) * k;
    c.shoulderUp += (P.shoulderUp - c.shoulderUp) * k;
    (["l", "r"] as const).forEach((s) => {
      (Object.keys(c[s]) as (keyof ArmPose)[]).forEach((key) => { c[s][key] += (P[s][key] - c[s][key]) * k; });
    });
    const breath = Math.sin(t * (1.4 + stress * 2.2)) * (0.008 + stress * 0.01);
    spine.current.rotation.x = c.spine + breath * 0.4;
    root.current.rotation.y = c.yaw;
    torso.current.scale.set(1, 1 + breath, 1 + breath * 0.6);
    shoulders.current.position.y = 0.47 + c.shoulderUp + breath * 0.2;
    (["l", "r"] as const).forEach((s) => {
      const a = arms[s].current, el = elbows[s].current, pp = c[s];
      let wob = 0;
      if (s === "r" && nonverbal.gesture === "wave_off") wob = Math.sin(t * 9) * 0.25;
      if (speaking && !["arms_crossed", "hands_on_hips"].includes(nonverbal.posture) && nonverbal.gesture === "none")
        wob = Math.sin(t * 3 + (s === "l" ? 0 : 1.7)) * 0.08;
      a.rotation.set(pp.sx + wob, 0, pp.sz);
      el.rotation.set(pp.ex + wob * 0.6, pp.ey, pp.ez);
    });
  });

  const arm = (s: "l" | "r") => {
    const x = s === "l" ? -sw : sw;
    return (
      <group ref={arms[s]} position={[x, 0, 0]}>
        <mesh position={[0, -0.13, 0]} material={mats.suit}><capsuleGeometry args={[f ? 0.042 : 0.05, 0.2, 6, 12]} /></mesh>
        <group ref={elbows[s]} position={[0, -0.27, 0]}>
          <mesh position={[0, -0.12, 0]} material={mats.suit}><capsuleGeometry args={[f ? 0.036 : 0.043, 0.19, 6, 12]} /></mesh>
          <mesh position={[0, -0.235, 0]} material={mats.shirt}><cylinderGeometry args={[0.04, 0.04, 0.025, 12]} /></mesh>
          <mesh position={[0, -0.285, 0]} scale={[0.85, 1.15, 0.5]} material={mats.skin}><sphereGeometry args={[0.042, 14, 12]} /></mesh>
        </group>
      </group>
    );
  };

  return (
    <group ref={root} position={position}>
      <group position={[0, hipY, 0]}>
        {/* pelvis */}
        <mesh material={mats.trousers} scale={[1, 0.6, 0.8]}><sphereGeometry args={[f ? 0.16 : 0.165, 18, 14]} /></mesh>
        {/* legs */}
        {([-1, 1] as const).map((sd) => (
          <group key={sd} position={[sd * 0.09, -0.02, 0]} rotation={[seated ? -Math.PI / 2 : 0, 0, 0]}>
            <mesh position={[0, -0.22, 0]} material={mats.trousers}><capsuleGeometry args={[0.07, 0.34, 6, 12]} /></mesh>
            <group position={[0, -0.45, 0]} rotation={[seated ? Math.PI / 2 : 0, 0, 0]}>
              <mesh position={[0, -0.21, 0]} material={mats.trousers}><capsuleGeometry args={[0.055, 0.34, 6, 12]} /></mesh>
              <mesh position={[0, -0.44, 0.05]} material={mats.shoe} scale={[1, 0.6, 1.9]}><sphereGeometry args={[0.05, 12, 10]} /></mesh>
            </group>
          </group>
        ))}
        {/* spine */}
        <group ref={spine}>
          <mesh ref={torso} position={[0, 0.27, 0]} material={mats.suit} scale={[f ? 0.9 : 1, 1, 0.62]}>
            <cylinderGeometry args={[sw + 0.01, f ? 0.12 : 0.15, 0.46, 28, 1]} />
          </mesh>
          <mesh position={[0, 0.48, 0]} material={mats.suit} scale={[(sw + 0.03) / 0.1, 0.55, 0.62 * (sw + 0.01) / 0.1]}><sphereGeometry args={[0.1, 24, 14, 0, Math.PI * 2, 0, Math.PI / 2]} /></mesh>
          <mesh position={[0, 0.04, 0]} material={mats.trousers} scale={[1, 0.35, 0.62]}><sphereGeometry args={[f ? 0.15 : 0.16, 20, 12]} /></mesh>
          {/* jacket lapels, shirt V & tie */}
          {[-1, 1].map((sd) => <mesh key={sd} position={[sd * 0.05, 0.36, 0.105]} rotation={[0.15, 0, sd * -0.35]}><boxGeometry args={[0.045, 0.24, 0.012]} /><meshStandardMaterial color={new THREE.Color(look.outfit).multiplyScalar(0.7)} roughness={0.5} /></mesh>)}
          <mesh position={[0, 0.115, 0.098]} material={mats.trousers}><boxGeometry args={[f ? 0.24 : 0.29, 0.035, 0.02]} /></mesh>
          <mesh position={[0, 0.4, 0.112]} rotation={[0.18, 0, Math.PI / 4]} material={mats.shirt}><boxGeometry args={[0.11, 0.11, 0.01]} /></mesh>
          {!f && <mesh position={[0, 0.31, 0.118]} rotation={[0.12, 0, 0]} material={mats.tie}><boxGeometry args={[0.03, 0.17, 0.01]} /></mesh>}
          <group ref={shoulders} position={[0, 0.47, 0]}>
            <mesh position={[0, 0.03, 0]} rotation={[0, 0, Math.PI / 2]} material={mats.suit}><capsuleGeometry args={[0.06, sw * 2 - 0.1, 6, 12]} /></mesh>
            {arm("l")}
            {arm("r")}
            {/* neck + head */}
            <mesh position={[0, 0.09, 0]} material={mats.skin}><cylinderGeometry args={[0.045, 0.05, 0.1, 14]} /></mesh>
            <group ref={head} position={[0, 0.235, 0.005]}>
              <mesh scale={[0.098, 0.128, 0.108]} material={mats.skin}><sphereGeometry args={[1, 32, 26]} /></mesh>
              {/* jaw/chin */}
              <mesh position={[0, -0.072, 0.03]} scale={[0.07, 0.05, 0.07]} material={mats.skin}><sphereGeometry args={[1, 20, 16]} /></mesh>
              {/* nose */}
              <mesh position={[0, -0.01, 0.106]} rotation={[0.3, 0, 0]} material={mats.skin}><coneGeometry args={[0.014, 0.04, 10]} /></mesh>
              {/* ears */}
              {[-1, 1].map((sd) => <mesh key={sd} position={[sd * 0.098, 0.0, 0]} scale={[0.012, 0.03, 0.02]} material={mats.skin}><sphereGeometry args={[1, 10, 8]} /></mesh>)}
              {/* hair */}
              <mesh position={[0, 0.03, -0.008]} scale={[0.104, 0.112, 0.114]} material={mats.hair}>
                <sphereGeometry args={[1, 28, 20, 0, Math.PI * 2, 0, Math.PI * (f ? 0.58 : 0.46)]} />
              </mesh>
              {f && <mesh position={[0, -0.06, -0.06]} scale={[0.115, 0.17, 0.08]} material={mats.hair}><sphereGeometry args={[1, 20, 16]} /></mesh>}
              {/* eyes */}
              {[-1, 1].map((sd, i) => (
                <group key={sd} position={[sd * 0.036, 0.018, 0.092]} ref={(g) => { if (g) eyes.current[i] = g; }}>
                  <mesh material={mats.eyeW} scale={[1, 0.75, 0.6]}><sphereGeometry args={[0.017, 16, 12]} /></mesh>
                  <mesh ref={(m) => { if (m) irises.current[i] = m; }} material={mats.iris} position={[0, 0, 0.009]}><sphereGeometry args={[0.0085, 12, 10]} /></mesh>
                </group>
              ))}
              {/* brows */}
              {[-1, 1].map((sd, i) => (
                <mesh key={sd} ref={(m) => { if (m) brows.current[i] = m; }} position={[sd * 0.037, 0.045, 0.1]} material={mats.hair}>
                  <boxGeometry args={[0.032, 0.0065, 0.008]} />
                </mesh>
              ))}
              {/* mouth */}
              <group position={[0, 0, 0.096]}>
                <mesh ref={mouthIn} position={[0, -0.06, -0.004]} material={mats.dark}><circleGeometry args={[0.022, 18]} /></mesh>
                <mesh ref={mouth} position={[0, -0.058, 0.004]} material={mats.lip} geometry={mouthGeometry(0, 0)} />
              </group>
            </group>
          </group>
        </group>
      </group>
    </group>
  );
}
