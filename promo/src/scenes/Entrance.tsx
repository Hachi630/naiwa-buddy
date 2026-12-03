import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { PetClip } from "../components/PetClip";
import { Bubble, Cursor } from "../components/ui";
import { C, useLayout } from "../theme";

/** 0:08 奶蛙从屏幕底边探出头，看一眼，跳上来站好 */
export const Entrance: React.FC = () => {
  const f = useCurrentFrame();
  const L = useLayout();
  const hidden = L.H + L.petH * 0.1; // 完全藏在底边下面
  const peek = L.H + L.petH * 0.72; // 只露出脑袋
  // 探头 → 停一下 → 跳起来 → 落地
  const footY =
    f < 30
      ? interpolate(f, [0, 16], [hidden + L.petH * 0.9, peek], {
          extrapolateRight: "clamp",
          easing: Easing.bezier(0.16, 1, 0.3, 1),
        })
      : f < 50
        ? interpolate(f, [30, 50], [peek, L.footY - L.petH * 0.35], {
            easing: Easing.bezier(0.2, 0.8, 0.3, 1),
          })
        : interpolate(f, [50, 62], [L.footY - L.petH * 0.35, L.footY], {
            extrapolateRight: "clamp",
            easing: Easing.bezier(0.5, 0, 0.9, 0.6),
          });
  const squash = interpolate(f, [62, 67, 76], [1, 0.86, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  return (
    <AbsoluteFill style={{ background: C.cream, overflow: "hidden" }}>
      <div
        style={{
          position: "absolute",
          inset: 0,
          scale: `${2 - squash} ${squash}`,
          transformOrigin: `${L.cx}px ${L.footY}px`,
        }}
      >
        <PetClip
          clip="idle_gaze"
          x={L.cx}
          y={footY}
          height={L.petH}
          frame={0}
        />
      </div>
      <Bubble
        text="嗨！"
        x={L.cx}
        y={L.footY - L.petH * 1.02}
        size={40 * L.unit}
        delay={64}
      />
      <Cursor x={L.cx + L.W * 0.18} y={L.H * 0.56} size={46 * L.unit} />
    </AbsoluteFill>
  );
};
