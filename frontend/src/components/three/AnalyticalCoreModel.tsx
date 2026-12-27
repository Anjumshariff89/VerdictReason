"use client";

import { useFrame } from "@react-three/fiber";
import { Float } from "@react-three/drei";
import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import type { ScrollChoreographyState } from "@/hooks/useLenisGsap";

interface AnalyticalCoreModelProps {
  isMobile: boolean;
  pointerRef: React.MutableRefObject<{ x: number; y: number }>;
  scrollStateRef?: React.MutableRefObject<ScrollChoreographyState>;
}

const PLATE_ANGLES = [0, Math.PI * 0.5, Math.PI, Math.PI * 1.5];

/**
 * Procedural Judicial Analytical Core:
 * - Inner faceted crystalline reasoning prism
 * - Nested burnished-gold & brushed-titanium gyroscopic rings
 * - Orbiting translucent glassmorphic evidence plates with hairline spatial filaments
 */
export function AnalyticalCoreModel({
  isMobile,
  pointerRef,
  scrollStateRef,
}: AnalyticalCoreModelProps) {
  const rootRef = useRef<THREE.Group>(null);
  const outerRingRef = useRef<THREE.Mesh>(null);
  const midRingRef = useRef<THREE.Mesh>(null);
  const innerRingRef = useRef<THREE.Mesh>(null);
  const prismRef = useRef<THREE.Mesh>(null);
  const platesGroupRef = useRef<THREE.Group>(null);
  const plateRefs = useRef<(THREE.Group | null)[]>([]);

  const ringSegments = isMobile ? 40 : 64;
  const plateCount = isMobile ? 2 : 4;

  const geometries = useMemo(() => {
    const outerRing = new THREE.TorusGeometry(2.15, 0.032, 16, ringSegments);
    const midRing = new THREE.TorusGeometry(1.62, 0.028, 16, ringSegments);
    const innerRing = new THREE.TorusGeometry(1.16, 0.022, 16, ringSegments);
    const prism = new THREE.OctahedronGeometry(0.68, 0);
    const innerCore = new THREE.IcosahedronGeometry(0.32, 1);
    const plate = new THREE.BoxGeometry(0.58, 0.78, 0.025);
    const goldBar = new THREE.BoxGeometry(0.42, 0.035, 0.008);
    const filament = new THREE.CylinderGeometry(0.005, 0.005, 1.45, 6);
    return { outerRing, midRing, innerRing, prism, innerCore, plate, goldBar, filament };
  }, [ringSegments]);

  const materials = useMemo(() => {
    const gold = new THREE.MeshStandardMaterial({
      color: new THREE.Color("#d4af37"),
      metalness: 0.9,
      roughness: 0.22,
      envMapIntensity: 1.25,
    });
    const titanium = new THREE.MeshStandardMaterial({
      color: new THREE.Color("#94a3b8"),
      metalness: 0.85,
      roughness: 0.3,
      envMapIntensity: 1.1,
    });
    const prismGlass = new THREE.MeshStandardMaterial({
      color: new THREE.Color("#1e3a5f"),
      metalness: 0.35,
      roughness: 0.14,
      transparent: true,
      opacity: 0.8,
      envMapIntensity: 1.4,
    });
    const emberCore = new THREE.MeshStandardMaterial({
      color: new THREE.Color("#f59e0b"),
      emissive: new THREE.Color("#d4af37"),
      emissiveIntensity: 0.85,
      metalness: 0.3,
      roughness: 0.2,
    });
    const evidencePlate = new THREE.MeshStandardMaterial({
      color: new THREE.Color("#0f172a"),
      metalness: 0.3,
      roughness: 0.22,
      transparent: true,
      opacity: 0.86,
      envMapIntensity: 1.15,
    });
    const filamentMat = new THREE.MeshBasicMaterial({
      color: new THREE.Color("#38bdf8"),
      transparent: true,
      opacity: 0.36,
    });
    return {
      gold,
      titanium,
      prismGlass,
      emberCore,
      evidencePlate,
      filamentMat,
    };
  }, []);

  useEffect(() => {
    return () => {
      Object.values(geometries).forEach((g) => g.dispose());
      Object.values(materials).forEach((m) => m.dispose());
    };
  }, [geometries, materials]);

  useFrame((state, delta) => {
    const dt = Math.min(delta, 0.05);
    const t = state.clock.elapsedTime;
    const sc = scrollStateRef?.current;
    const spread = sc ? sc.plateSpread : 0;
    const ringSep = sc ? sc.ringSeparation : 0;
    const prismFocus = sc ? sc.prismFocus : 0;
    const plateAlign = sc ? sc.plateAlign : 0;
    const filamentOpacity = sc ? sc.filamentOpacity : 0.36;

    if (rootRef.current) {
      const targetRotY = pointerRef.current.x * 0.32;
      const targetRotX = -pointerRef.current.y * 0.2;
      rootRef.current.rotation.y = THREE.MathUtils.lerp(
        rootRef.current.rotation.y,
        targetRotY,
        1 - Math.exp(-3.5 * dt)
      );
      rootRef.current.rotation.x = THREE.MathUtils.lerp(
        rootRef.current.rotation.x,
        targetRotX,
        1 - Math.exp(-3.5 * dt)
      );
    }

    if (outerRingRef.current) {
      outerRingRef.current.rotation.z += dt * 0.14;
      outerRingRef.current.rotation.x = Math.PI * 0.36 + Math.sin(t * 0.35) * 0.08;
      outerRingRef.current.position.z = THREE.MathUtils.lerp(
        outerRingRef.current.position.z,
        ringSep * 0.95,
        1 - Math.exp(-6 * dt)
      );
      outerRingRef.current.position.y = THREE.MathUtils.lerp(
        outerRingRef.current.position.y,
        ringSep * 0.32,
        1 - Math.exp(-6 * dt)
      );
    }
    if (midRingRef.current) {
      midRingRef.current.rotation.y -= dt * 0.22;
      midRingRef.current.rotation.z = Math.PI * 0.22 + Math.cos(t * 0.4) * 0.1;
      midRingRef.current.position.z = THREE.MathUtils.lerp(
        midRingRef.current.position.z,
        -ringSep * 0.65,
        1 - Math.exp(-6 * dt)
      );
      midRingRef.current.position.y = THREE.MathUtils.lerp(
        midRingRef.current.position.y,
        -ringSep * 0.25,
        1 - Math.exp(-6 * dt)
      );
    }
    if (innerRingRef.current) {
      innerRingRef.current.rotation.x += dt * 0.28;
      innerRingRef.current.rotation.y += dt * 0.16;
      const innerScale = 1 + prismFocus * 0.18;
      innerRingRef.current.scale.setScalar(
        THREE.MathUtils.lerp(innerRingRef.current.scale.x, innerScale, 1 - Math.exp(-6 * dt))
      );
    }
    if (prismRef.current) {
      prismRef.current.rotation.y += dt * 0.3;
      prismRef.current.rotation.z = Math.sin(t * 0.45) * 0.06;
      const prismScale = 1 + prismFocus * 0.24;
      prismRef.current.scale.setScalar(
        THREE.MathUtils.lerp(prismRef.current.scale.x, prismScale, 1 - Math.exp(-6 * dt))
      );
    }
    if (platesGroupRef.current) {
      platesGroupRef.current.rotation.y = THREE.MathUtils.lerp(
        platesGroupRef.current.rotation.y,
        plateAlign > 0.1 ? 0 : platesGroupRef.current.rotation.y - dt * 0.11,
        plateAlign > 0.1 ? 1 - Math.exp(-4 * dt) : 1
      );
    }

    materials.filamentMat.opacity = filamentOpacity;

    const count = plateCount;
    for (let i = 0; i < count; i++) {
      const grp = plateRefs.current[i];
      if (!grp) continue;
      const angle = PLATE_ANGLES[i];
      const baseRadius = 2.65 + spread * 0.85;
      const orbX = Math.cos(angle) * baseRadius;
      const orbZ = Math.sin(angle) * baseRadius;
      const orbY = i % 2 === 0 ? 0.26 + spread * 0.2 : -0.22 - spread * 0.2;

      const arcX = (i - (count - 1) / 2) * 1.18;
      const arcY = -0.15 + Math.abs(i - (count - 1) / 2) * 0.08;
      const arcZ = 1.45 - Math.abs(i - (count - 1) / 2) * 0.25;

      grp.position.x = THREE.MathUtils.lerp(orbX, arcX, plateAlign);
      grp.position.y = THREE.MathUtils.lerp(orbY, arcY, plateAlign);
      grp.position.z = THREE.MathUtils.lerp(orbZ, arcZ, plateAlign);

      const orbRotY = -angle + Math.PI * 0.5;
      grp.rotation.y = THREE.MathUtils.lerp(orbRotY, 0, plateAlign);
      grp.rotation.z = THREE.MathUtils.lerp(0.08, 0, plateAlign);
    }
  });

  const activeAngles = PLATE_ANGLES.slice(0, plateCount);

  return (
    <Float speed={1.35} rotationIntensity={0.12} floatIntensity={0.28}>
      <group ref={rootRef} position={[0, 0.15, 0]}>
        {/* Outer Burnished Gold Gyroscopic Ring */}
        <mesh
          ref={outerRingRef}
          geometry={geometries.outerRing}
          material={materials.gold}
          castShadow={!isMobile}
        />

        {/* Mid Brushed Titanium Ring */}
        <mesh
          ref={midRingRef}
          geometry={geometries.midRing}
          material={materials.titanium}
          castShadow={!isMobile}
        />

        {/* Inner Gold Precision Ring */}
        <mesh
          ref={innerRingRef}
          geometry={geometries.innerRing}
          material={materials.gold}
        />

        {/* Central Faceted Judicial Reasoning Prism + Ember Core */}
        <mesh
          ref={prismRef}
          geometry={geometries.prism}
          material={materials.prismGlass}
          castShadow={!isMobile}
        >
          <mesh geometry={geometries.innerCore} material={materials.emberCore} />
        </mesh>

        {/* Orbiting Evidence Plates & Spatial Filaments */}
        <group ref={platesGroupRef}>
          {activeAngles.map((angle, idx) => {
            const radius = 2.65;
            const x = Math.cos(angle) * radius;
            const z = Math.sin(angle) * radius;
            const y = idx % 2 === 0 ? 0.26 : -0.22;
            return (
              <group
                key={angle}
                ref={(el) => {
                  plateRefs.current[idx] = el;
                }}
                position={[x, y, z]}
                rotation={[0, -angle + Math.PI * 0.5, 0.08]}
              >
                <mesh
                  geometry={geometries.plate}
                  material={materials.evidencePlate}
                />
                {/* Gold header accent bar on each evidence plate */}
                <mesh
                  position={[0, 0.28, 0.018]}
                  geometry={geometries.goldBar}
                  material={materials.gold}
                />
                {/* Hairline spatial link toward core */}
                <mesh
                  position={[0, 0, -0.72]}
                  rotation={[Math.PI * 0.5, 0, 0]}
                  geometry={geometries.filament}
                  material={materials.filamentMat}
                />
              </group>
            );
          })}
        </group>
      </group>
    </Float>
  );
}
