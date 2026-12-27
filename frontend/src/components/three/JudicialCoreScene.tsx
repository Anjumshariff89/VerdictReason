"use client";

import { ContactShadows, Environment } from "@react-three/drei";
import { Canvas, useFrame } from "@react-three/fiber";
import { Suspense, useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { AnalyticalCoreModel } from "@/components/three/AnalyticalCoreModel";
import type { ScrollChoreographyState } from "@/hooks/useLenisGsap";

interface JudicialCoreSceneProps {
  onContextLost?: () => void;
  scrollStateRef?: React.MutableRefObject<ScrollChoreographyState>;
}

function ScrollCameraRig({
  isMobile,
  scrollStateRef,
}: {
  isMobile: boolean;
  scrollStateRef?: React.MutableRefObject<ScrollChoreographyState>;
}) {
  useFrame((state, delta) => {
    const sc = scrollStateRef?.current;
    if (!sc) return;
    const dt = Math.min(delta, 0.05);
    const k = 1 - Math.exp(-5.5 * dt);
    const zOffset = isMobile ? 1.4 : 0;
    state.camera.position.x = THREE.MathUtils.lerp(state.camera.position.x, sc.camX, k);
    state.camera.position.y = THREE.MathUtils.lerp(state.camera.position.y, sc.camY, k);
    state.camera.position.z = THREE.MathUtils.lerp(state.camera.position.z, sc.camZ + zOffset, k);
    state.camera.rotation.y = THREE.MathUtils.lerp(state.camera.rotation.y, sc.camRotY, k);
  });
  return null;
}

/**
 * Interactive WebGL hero scene for VerdictReason Overview (`/`).
 * Uses local CC0 HDRI lighting, ACES filmic tone mapping, and baked contact shadows.
 */
export function JudicialCoreScene({
  onContextLost,
  scrollStateRef,
}: JudicialCoreSceneProps) {
  const [isMobile, setIsMobile] = useState(false);
  const [isTabVisible, setIsTabVisible] = useState(true);
  const pointerRef = useRef({ x: 0, y: 0 });
  const canvasElRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const mq = window.matchMedia("(max-width: 767px)");
    const update = () => setIsMobile(mq.matches);
    update();
    mq.addEventListener("change", update);
    return () => mq.removeEventListener("change", update);
  }, []);

  useEffect(() => {
    if (typeof document === "undefined") return;
    const onVis = () => setIsTabVisible(!document.hidden);
    onVis();
    document.addEventListener("visibilitychange", onVis);
    return () => document.removeEventListener("visibilitychange", onVis);
  }, []);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const onPointerMove = (e: PointerEvent) => {
      const nx = (e.clientX / window.innerWidth) * 2 - 1;
      const ny = (e.clientY / window.innerHeight) * 2 - 1;
      pointerRef.current.x = THREE.MathUtils.clamp(nx, -1, 1);
      pointerRef.current.y = THREE.MathUtils.clamp(ny, -1, 1);
    };
    const onTouchMove = (e: TouchEvent) => {
      if (e.touches.length === 0) return;
      const touch = e.touches[0];
      const nx = (touch.clientX / window.innerWidth) * 2 - 1;
      const ny = (touch.clientY / window.innerHeight) * 2 - 1;
      pointerRef.current.x = THREE.MathUtils.clamp(nx, -1, 1);
      pointerRef.current.y = THREE.MathUtils.clamp(ny, -1, 1);
    };

    window.addEventListener("pointermove", onPointerMove, { passive: true });
    window.addEventListener("touchmove", onTouchMove, { passive: true });
    return () => {
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("touchmove", onTouchMove);
    };
  }, []);

  useEffect(() => {
    const canvas = canvasElRef.current;
    if (!canvas) return;
    const handleLost = (e: Event) => {
      e.preventDefault();
      onContextLost?.();
    };
    canvas.addEventListener("webglcontextlost", handleLost);
    return () => {
      canvas.removeEventListener("webglcontextlost", handleLost);
    };
  }, [onContextLost]);

  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 overflow-hidden bg-[#0B111E]"
    >
      <Canvas
        frameloop={isTabVisible ? "always" : "never"}
        dpr={isMobile ? [1, 1.5] : [1, 1.5]}
        camera={{
          position: isMobile ? [0, 0.3, 7.6] : [0, 0.25, 6.2],
          fov: isMobile ? 46 : 40,
          near: 0.1,
          far: 45,
        }}
        gl={{
          antialias: !isMobile,
          powerPreference: "high-performance",
          toneMapping: THREE.ACESFilmicToneMapping,
          toneMappingExposure: 1.05,
        }}
        onCreated={({ gl }) => {
          canvasElRef.current = gl.domElement;
        }}
      >
        <color attach="background" args={["#0B111E"]} />
        <fog attach="fog" args={["#0B111E", 9, 22]} />

        {/* Ambient + Key/Rim Lighting */}
        <ambientLight intensity={0.4} color="#cbd5e1" />
        <directionalLight
          position={[4.5, 6, 4.5]}
          intensity={1.55}
          color="#fef3c7"
        />
        <pointLight position={[-4.5, -2.5, 3]} intensity={0.85} color="#38bdf8" />
        <pointLight position={[0, -3.5, -3]} intensity={0.75} color="#d4af37" />

        <Suspense fallback={null}>
          <Environment files="/assets/cc0/studio_small_09_1k.hdr" />
          <ScrollCameraRig isMobile={isMobile} scrollStateRef={scrollStateRef} />
          <AnalyticalCoreModel
            isMobile={isMobile}
            pointerRef={pointerRef}
            scrollStateRef={scrollStateRef}
          />
          {!isMobile && (
            <ContactShadows
              position={[0, -2.35, 0]}
              opacity={0.42}
              scale={10}
              blur={2.2}
              far={4}
              frames={1}
              resolution={256}
              color="#020617"
            />
          )}
        </Suspense>
      </Canvas>

      {/* Contrast Scrim to preserve crisp foreground text readability */}
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_50%_38%,rgba(11,17,30,0.42)_0%,rgba(11,17,30,0.72)_62%,rgba(7,10,18,0.92)_100%)]" />
    </div>
  );
}
