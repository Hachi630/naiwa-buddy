import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { PetClip } from "../components/PetClip";
import { Title } from "../components/ui";
import { C, SANS, useLayout } from "../theme";

export const POSES_FRAMES = 90;

/** 摆姿势：先练功（扎马步），再抱手臂。"它还会摆姿势" */
export const Poses: React.FC = () => {
  const f = useCurrentFrame();
  const L = useLayout();
  const second = f >= 45;
  const local = second ? f - 45 : f;
  const pop = interpolate(local, [0, 4, 10], [1.07, 0.97, 1], {
    extrapolateRight: "clamp",
  });
  return (
    <AbsoluteFill style={{ background: C.cream, overflow: "hidden" }}>
      <div
        style={{
          position: "absolute",
          inset: 0,
          scale: String(pop),
          transformOrigin: `${L.cx}px ${L.footY}px`,
        }}
      >
        <PetClip clip="poses" x={L.cx} y={L.footY} height={L.petH} frame={f} />
      </div>
      <Title
        text="它还会摆姿势"
        x={L.cx}
        y={L.titleY}
        size={L.titleSize}
        delay={2}
      />
      <div
        style={{
          position: "absolute",
          left: 0,
          width: L.W,
          top: L.vertical ? L.H * 0.86 : L.H * 0.225,
          textAlign: "center",
          fontFamily: SANS,
          fontSize: L.subSize,
          color: C.inkSoft,
          letterSpacing: "0.2em",
        }}
      >
        {second ? "抱手臂" : "练功"}
      </div>
    </AbsoluteFill>
  );
};
