import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { PetClip } from "../components/PetClip";
import { Title } from "../components/ui";
import { C, SANS, useLayout } from "../theme";

// 和 tools/render_clips.py 里 OUTFITS 的顺序一致，每套 20 帧
const NAMES = [
  "女仆",
  "水手服",
  "魔法少女",
  "巫女",
  "公主",
  "哥特萝莉",
  "小猫",
]; // 最后停在小猫版
const EACH = 14; // 画面上每套停多久（素材每套 20 帧，只用前 14 帧）

/** 0:33 换装快剪：每 20 帧换一套，换的时候"啵"地弹一下。"今天穿什么？" */
export const Outfits: React.FC = () => {
  const f = useCurrentFrame();
  const L = useLayout();
  const idx = Math.min(NAMES.length - 1, Math.floor(f / EACH));
  const local = f - idx * EACH;
  const pop =
    idx < NAMES.length
      ? interpolate(local, [0, 4, 10], [1.08, 0.97, 1], {
          extrapolateRight: "clamp",
        })
      : 1;
  const flash = interpolate(local, [0, 6], [0.3, 0], {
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
        <PetClip
          clip="outfits"
          x={L.cx}
          y={L.footY}
          height={L.petH}
          frame={idx * 20 + Math.min(local, 19)}
        />
      </div>
      <AbsoluteFill
        style={{
          background: "#fff",
          opacity: f < NAMES.length * EACH ? flash : 0,
        }}
      />
      <Title
        text="今天穿什么"
        x={L.cx}
        y={L.titleY}
        size={L.titleSize}
        delay={0}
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
        {NAMES[idx]}
      </div>
    </AbsoluteFill>
  );
};
