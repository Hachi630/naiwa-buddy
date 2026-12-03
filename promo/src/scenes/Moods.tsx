import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { PetClip } from "../components/PetClip";
import { Cursor, Hearts, Title } from "../components/ui";
import { C, useLayout } from "../theme";

/** 前半（2 秒）：摸头冒爱心；后半（2 秒）：被拎起来甩。"它会撒娇，" "也会闹脾气。" */
export const Moods: React.FC = () => {
  const f = useCurrentFrame();
  const L = useLayout();
  const u = L.unit;
  const half = 60;
  const headY = L.footY - L.petH;
  // 后半：被拎起来，左右甩
  const g = f - half;
  const lift = interpolate(g, [0, 10], [0, L.petH * 0.22], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const swing = g > 0 ? Math.sin(g / 4.5) * 70 * u * Math.min(1, g / 12) : 0;
  return (
    <AbsoluteFill style={{ background: C.cream, overflow: "hidden" }}>
      {f < half ? (
        <>
          <PetClip clip="pat" x={L.cx} y={L.footY} height={L.petH} loop />
          <Hearts
            x={L.cx}
            y={headY + L.petH * 0.05}
            size={44 * u}
            start={8}
            count={9}
            every={8}
          />
          <Cursor
            x={L.cx - 30 * u + Math.sin(f / 4) * 40 * u}
            y={headY + L.petH * 0.04}
            size={50 * u}
            hand
          />
        </>
      ) : (
        <div
          style={{
            position: "absolute",
            inset: 0,
            rotate: `${swing * 0.04}deg`,
            transformOrigin: `${L.cx + swing}px ${L.footY - L.petH - lift}px`,
          }}
        >
          <PetClip
            clip="shake"
            x={L.cx + swing}
            y={L.footY - lift}
            height={L.petH}
            loop
          />
        </div>
      )}
      <Title
        text="它会撒娇"
        x={L.vertical ? L.cx : L.cx - 230 * u}
        y={L.titleY}
        size={L.titleSize}
        delay={6}
        maxWidth={L.vertical ? L.W : 600 * u}
      />
      <Title
        text="也会闹脾气"
        x={L.vertical ? L.cx : L.cx + 260 * u}
        y={L.vertical ? L.titleY + L.titleSize * 1.3 : L.titleY}
        size={L.titleSize}
        delay={half + 4}
        maxWidth={L.vertical ? L.W : 640 * u}
      />
    </AbsoluteFill>
  );
};
