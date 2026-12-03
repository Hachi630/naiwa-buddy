import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { CLIPS } from "../clipsMeta";
import { clipPoint, PetClip } from "../components/PetClip";
import { Bubble, Cursor, Title } from "../components/ui";
import { C, SANS, useLayout } from "../theme";

export const FEED_FRAMES = 125;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** 右键 → 喂食 → 蛋糕：蛋糕从天上掉到嘴边，奶蛙一口一口啃完、嚼一嚼。"饿了就喂喂它" */
export const Feed: React.FC = () => {
  const f = useCurrentFrame();
  const L = useLayout();
  const u = L.unit;
  const petX = L.vertical ? L.W * 0.28 : L.W * 0.42; // 竖版靠左，给右边的菜单留地方
  const mouth = clipPoint(
    "idle_gaze",
    petX,
    L.footY,
    L.petH,
    CLIPS.idle_gaze.mouthX,
    CLIPS.idle_gaze.mouthY,
  );

  // 右键菜单（和桌宠里一样的奶黄色圆角菜单）
  const menuX = petX + L.petH * 0.22;
  const menuY = L.footY - L.petH * 0.62;
  const itemH = 46 * u;
  const menuOn = f >= 6 && f < 36;
  const subOn = f >= 14 && f < 36;
  const cur =
    f < 6
      ? { x: petX + 40 * u, y: menuY + 10 * u }
      : f < 14
        ? { x: menuX + 120 * u, y: menuY + itemH * 0.9 }
        : {
            x: menuX + 300 * u,
            y: interpolate(
              f,
              [16, 26],
              [menuY + itemH * 0.9, menuY + itemH * 2.1],
              { ...clamp, easing: Easing.bezier(0.45, 0, 0.55, 1) },
            ),
          };
  const click = (at: number) =>
    interpolate(f, [at, at + 3, at + 7], [0, 1, 0], clamp);

  // 蛋糕：36 帧从上面掉下来，落到嘴边；之后 3 口吃完
  const fall = interpolate(f, [36, 50], [0, 1], {
    ...clamp,
    easing: Easing.bezier(0.5, 0, 0.9, 0.5),
  });
  const cakeY = mouth.y - L.H * 0.6 * (1 - fall) + 18 * u;
  const bites = f < 58 ? 0 : f < 70 ? 1 : f < 82 ? 2 : 3;
  const cakeScale = [1, 0.7, 0.42, 0][bites];
  const chewing = f >= 50;
  // 嚼：用吃文件素材里"嚼"的那一段（第 45~110 帧）
  const eatF = Math.min(110, 45 + (f - 50));

  return (
    <AbsoluteFill style={{ background: C.cream, overflow: "hidden" }}>
      <PetClip
        clip={chewing ? "eat" : "idle_gaze"}
        x={petX}
        y={L.footY}
        height={L.petH}
        frame={chewing ? eatF : 0}
      />
      {f >= 36 && cakeScale > 0 && (
        <div
          style={{
            position: "absolute",
            left: mouth.x,
            top: cakeY,
            fontSize: 110 * u,
            translate: "-50% -50%",
            scale: String(cakeScale),
            rotate: `${(1 - fall) * -30}deg`,
          }}
        >
          🍰
        </div>
      )}
      {/* 每咬一口溅几粒碎屑 */}
      {[58, 70, 82].map((b) =>
        f >= b && f < b + 14
          ? [0, 1, 2, 3, 4].map((i) => {
              const t = (f - b) / 14;
              const a = -Math.PI / 2 + (i - 2) * 0.55;
              return (
                <div
                  key={`${b}-${i}`}
                  style={{
                    position: "absolute",
                    left: mouth.x + Math.cos(a) * t * 70 * u,
                    top: mouth.y + Math.sin(a) * t * 50 * u + t * t * 60 * u,
                    width: 9 * u,
                    height: 9 * u,
                    borderRadius: 2,
                    background: i % 2 ? "#F4D9A8" : "#E58FA0",
                    opacity: 1 - t,
                  }}
                />
              );
            })
          : null,
      )}
      {menuOn && (
        <div
          style={{
            position: "absolute",
            left: menuX,
            top: menuY,
            width: 230 * u,
            background: C.cream,
            border: `2px solid ${C.gold}`,
            borderRadius: 14 * u,
            padding: `${6 * u}px`,
            fontFamily: SANS,
            fontSize: 24 * u,
            color: "#5A4A1F",
            boxShadow: "0 10px 30px rgba(120,90,20,0.15)",
          }}
        >
          {["😆 哈哈大笑", "🍙 喂食", "👗 装扮"].map((t, i) => (
            <div
              key={t}
              style={{
                height: itemH,
                lineHeight: `${itemH}px`,
                padding: `0 ${14 * u}px`,
                borderRadius: 9 * u,
                background: i === 1 && f >= 10 ? "#FFE27A" : "transparent",
              }}
            >
              {t}{" "}
              {i > 0 ? (
                <span style={{ float: "right", opacity: 0.6 }}>›</span>
              ) : null}
            </div>
          ))}
        </div>
      )}
      {subOn && (
        <div
          style={{
            position: "absolute",
            left: menuX + 236 * u,
            top: menuY + itemH * 0.6,
            width: 200 * u,
            background: C.cream,
            border: `2px solid ${C.gold}`,
            borderRadius: 14 * u,
            padding: `${6 * u}px`,
            fontFamily: SANS,
            fontSize: 24 * u,
            color: "#5A4A1F",
            boxShadow: "0 10px 30px rgba(120,90,20,0.15)",
          }}
        >
          {["🐟 小鱼干", "🍰 蛋糕", "🐛 虫虫", "🧋 奶茶"].map((t, i) => (
            <div
              key={t}
              style={{
                height: itemH,
                lineHeight: `${itemH}px`,
                padding: `0 ${14 * u}px`,
                borderRadius: 9 * u,
                background: i === 1 && f >= 25 ? "#FFE27A" : "transparent",
              }}
            >
              {t}
            </div>
          ))}
        </div>
      )}
      {f < 36 && (
        <Cursor
          x={cur.x}
          y={cur.y}
          size={46 * u}
          click={click(4) + click(30)}
        />
      )}
      <Bubble
        text="啊呜，好好吃！"
        x={petX}
        y={L.footY - L.petH * 1.04}
        size={34 * u}
        delay={60}
        out={FEED_FRAMES - 12}
      />
      <Title
        text="饿了就喂喂它"
        x={L.cx}
        y={L.titleY}
        size={L.titleSize}
        delay={4}
      />
    </AbsoluteFill>
  );
};
