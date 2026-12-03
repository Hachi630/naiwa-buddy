import { Audio } from "@remotion/media";
import {
  AbsoluteFill,
  Easing,
  interpolate,
  Sequence,
  staticFile,
  useCurrentFrame,
} from "remotion";
import { PetClip } from "../components/PetClip";
import { Title } from "../components/ui";
import { C, useLayout } from "../theme";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** 1:02 屏幕一红：红衣奶蛙甩马尾、开扇子摆架势。"红衣奶蛙，参上。" */
export const RedNinja: React.FC<{ duration?: number }> = ({
  duration = 240,
}) => {
  const f = useCurrentFrame();
  const L = useLayout();
  const u = L.unit;
  const wipe = interpolate(f, [0, 14], [0, 1], {
    ...clamp,
    easing: Easing.bezier(0.7, 0, 0.3, 1),
  });
  const r = Math.hypot(L.W, L.H) * wipe;
  const pop = interpolate(f, [8, 20], [0.7, 1], {
    ...clamp,
    easing: Easing.bezier(0.34, 1.56, 0.64, 1),
  });
  const fade = interpolate(f, [duration - 16, duration], [0, 1], clamp);
  // 素材 90 帧：来回播（ping-pong），一直摆着架势
  const n = 90;
  const k = f % (2 * n - 2);
  const frame = k < n ? k : 2 * n - 2 - k;
  const ph = L.petH * 1.05;
  return (
    <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
      <div
        style={{
          position: "absolute",
          left: L.cx - r,
          top: L.H / 2 - r,
          width: r * 2,
          height: r * 2,
          borderRadius: "50%",
          background: `radial-gradient(circle at 50% 50%, #E0353F 0%, ${C.red} 45%, #7A0E18 100%)`,
        }}
      />
      {/* 背景的大圆纹，慢慢转 */}
      <div
        style={{
          position: "absolute",
          left: L.cx - 420 * u,
          top: (L.vertical ? L.H * 0.5 : L.H * 0.52) - 420 * u,
          width: 840 * u,
          height: 840 * u,
          borderRadius: "50%",
          border: `${6 * u}px solid rgba(255,255,255,0.14)`,
          opacity: wipe,
          rotate: `${f * 0.3}deg`,
        }}
      />
      <div
        style={{
          position: "absolute",
          inset: 0,
          scale: String(pop),
          transformOrigin: `${L.cx}px ${L.footY}px`,
          opacity: wipe,
        }}
      >
        <PetClip clip="mai" x={L.cx} y={L.footY} height={ph} frame={frame} />
      </div>
      <Title
        text="不知火蛙　参上"
        x={L.cx}
        y={L.titleY}
        size={L.titleSize}
        delay={14}
        color="#FFF6E6"
      />
      <Sequence from={10} layout="none">
        <Audio src={staticFile("audio/gagadilaxia.mp3")} />
      </Sequence>
      <AbsoluteFill style={{ background: C.cream, opacity: fade }} />
    </AbsoluteFill>
  );
};
