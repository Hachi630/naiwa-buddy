import { Audio } from "@remotion/media";
import {
  AbsoluteFill,
  Easing,
  interpolate,
  Sequence,
  staticFile,
  useCurrentFrame,
} from "remotion";
import { CLIPS } from "../clipsMeta";
import { clipPoint, PetClip } from "../components/PetClip";
import { Cursor, Title } from "../components/ui";
import { C, SANS, useLayout } from "../theme";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** 一个文件图标（白纸 + 折角 + 文件名） */
const FileIcon: React.FC<{ size: number; label?: boolean }> = ({
  size,
  label = true,
}) => (
  <div style={{ width: size, textAlign: "center" }}>
    <svg viewBox="0 0 40 50" width={size * 0.62} height={size * 0.78}>
      <path
        d="M3 2 H27 L37 12 V48 H3 Z"
        fill="#fff"
        stroke="#9AA3AE"
        strokeWidth="1.6"
        strokeLinejoin="round"
      />
      <path
        d="M27 2 V12 H37"
        fill="#E6EAF0"
        stroke="#9AA3AE"
        strokeWidth="1.6"
        strokeLinejoin="round"
      />
      {[20, 26, 32, 38].map((y) => (
        <line
          key={y}
          x1="9"
          x2="31"
          y1={y}
          y2={y}
          stroke="#C5CCD6"
          strokeWidth="2"
        />
      ))}
    </svg>
    {label && (
      <div
        style={{
          fontFamily: SANS,
          fontSize: size * 0.15,
          color: C.ink,
          marginTop: size * 0.04,
        }}
      >
        不要的文件.txt
      </div>
    )}
  </div>
);

// 啃 + 嚼在素材里是第 0~110 帧（这里 2 倍速快进），第 111 帧开始哈哈大笑（正常速度，笑 3 秒）
const EAT_AT = 66; // 本场景第几帧开始啃
export const LAUGH_AT = 122; // 本场景第几帧开始笑
const LAUGH_CLIP = 111; // 素材里笑从第几帧开始
export const LAUGH_FRAMES = 90; // 笑多久（3 秒）
export const EAT_SCENE_FRAMES = LAUGH_AT + LAUGH_FRAMES;

/** 0:25 右键 → "让奶蛙吃掉" → 舌头嗖地伸过去，卷住文件拉回来 → 啃、嚼、哈哈大笑 */
export const EatFile: React.FC = () => {
  const f = useCurrentFrame();
  const L = useLayout();
  const u = L.unit;
  const petX = L.vertical ? L.W * 0.36 : L.W * 0.3;
  const footY = L.vertical ? L.H * 0.86 : L.footY;
  const ph = L.petH * 0.95;
  const fileX = L.vertical ? L.W * 0.7 : L.W * 0.72;
  const fileY = L.vertical ? L.H * 0.36 : L.H * 0.36;
  const iconS = 170 * u;

  // 鼠标：移到文件上 → 右键 → 移到菜单最后一项 → 点
  const cur0 = { x: fileX + L.W * 0.14, y: fileY + L.H * 0.22 };
  const cur1 = { x: fileX + iconS * 0.1, y: fileY + iconS * 0.1 };
  const menu = { x: fileX + iconS * 0.55, y: fileY + iconS * 0.35 };
  const item = { x: menu.x + 120 * u, y: menu.y + 3.5 * 52 * u };
  const k1 = interpolate(f, [0, 10], [0, 1], {
    ...clamp,
    easing: Easing.bezier(0.45, 0, 0.55, 1),
  });
  const k2 = interpolate(f, [15, 24], [0, 1], {
    ...clamp,
    easing: Easing.bezier(0.45, 0, 0.55, 1),
  });
  const cx =
    f < 15 ? cur0.x + (cur1.x - cur0.x) * k1 : cur1.x + (item.x - cur1.x) * k2;
  const cy =
    f < 15 ? cur0.y + (cur1.y - cur0.y) * k1 : cur1.y + (item.y - cur1.y) * k2;
  const click = (at: number) =>
    interpolate(f, [at, at + 3, at + 7], [0, 1, 0], clamp);
  const menuOn = f >= 12 && f < 30;
  const menuPop = interpolate(f, [12, 17], [0.85, 1], {
    ...clamp,
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  // 舌头：32 伸出去、40 卷住、45~63 拉回来
  const clip = f < 30 ? "idle_gaze" : f < EAT_AT ? "tongue" : "eat";
  const mouth = clipPoint(
    "tongue",
    petX,
    footY,
    ph,
    CLIPS.tongue.mouthX,
    CLIPS.tongue.mouthY,
  );
  const target = { x: fileX + iconS * 0.5, y: fileY + iconS * 0.38 };
  const reach =
    f < 32
      ? 0
      : f < 40
        ? interpolate(f, [32, 40], [0, 1], {
            easing: Easing.bezier(0.16, 1, 0.3, 1),
          })
        : f < 45
          ? 1
          : interpolate(f, [45, 63], [1, 0], {
              ...clamp,
              easing: Easing.bezier(0.65, 0, 0.35, 1),
            });
  const holding = f >= 40 && f < 63;
  const tip = {
    x: mouth.x + (target.x - mouth.x) * reach,
    y: mouth.y + (target.y - mouth.y) * reach,
  };
  const len = Math.hypot(tip.x - mouth.x, tip.y - mouth.y);
  const nx = len ? -(tip.y - mouth.y) / len : 0;
  const ny = len ? (tip.x - mouth.x) / len : 0;
  const curve = len * 0.16 + Math.sin(f * 1.1) * Math.min(14, len * 0.05) * u;
  const ctrl = {
    x: (mouth.x + tip.x) / 2 + nx * curve,
    y: (mouth.y + tip.y) / 2 + ny * curve,
  };
  const path = `M ${mouth.x} ${mouth.y} Q ${ctrl.x} ${ctrl.y} ${tip.x} ${tip.y}`;
  const tw = 26 * u * (ph / 600);
  const spin = (f - 40) * 28;
  const shrink = 0.5 + 0.5 * reach;

  return (
    <AbsoluteFill style={{ background: C.cream, overflow: "hidden" }}>
      {/* 文件（被卷走之前在原地） */}
      {f < 40 && (
        <div style={{ position: "absolute", left: fileX, top: fileY }}>
          <FileIcon size={iconS} />
        </div>
      )}
      {/* 奶蛙：站着 → 张嘴 → 啃、嚼、笑 */}
      <PetClip
        clip={clip}
        x={petX}
        y={footY}
        height={ph}
        frame={
          clip === "idle_gaze"
            ? 0
            : clip === "tongue"
              ? f - 30
              : f < LAUGH_AT
                ? (f - EAT_AT) * 2
                : LAUGH_CLIP + (f - LAUGH_AT)
        }
      />
      {/* 舌头 */}
      {reach > 0.01 && (
        <svg
          style={{ position: "absolute", inset: 0 }}
          width={L.W}
          height={L.H}
        >
          <path
            d={path}
            stroke="#AA2D4B"
            strokeWidth={tw + 6 * u}
            fill="none"
            strokeLinecap="round"
          />
          <path
            d={path}
            stroke="#F06987"
            strokeWidth={tw}
            fill="none"
            strokeLinecap="round"
          />
          <path
            d={path}
            stroke="#FFA5B9"
            strokeWidth={tw * 0.25}
            fill="none"
            strokeLinecap="round"
          />
          <ellipse
            cx={tip.x}
            cy={tip.y}
            rx={tw * 0.75}
            ry={tw * 0.65}
            fill="#F06987"
            stroke="#AA2D4B"
            strokeWidth={2 * u}
          />
        </svg>
      )}
      {/* 卷在舌尖上的文件：边拉边转、越来越小 */}
      {holding && (
        <div
          style={{
            position: "absolute",
            left: tip.x,
            top: tip.y,
            translate: "-50% -50%",
            rotate: `${spin}deg`,
            scale: String(shrink),
          }}
        >
          <FileIcon size={iconS} label={false} />
        </div>
      )}
      {/* 资源管理器的右键菜单 */}
      {menuOn && (
        <div
          style={{
            position: "absolute",
            left: menu.x,
            top: menu.y,
            width: 330 * u,
            background: "#fff",
            borderRadius: 12 * u,
            boxShadow: "0 12px 40px rgba(0,0,0,0.18)",
            padding: `${8 * u}px`,
            fontFamily: SANS,
            fontSize: 26 * u,
            color: "#222",
            scale: String(menuPop),
            transformOrigin: "0 0",
          }}
        >
          {["打开", "复制", "重命名", "🐸 让奶蛙吃掉"].map((t, i) => (
            <div
              key={t}
              style={{
                padding: `${10 * u}px ${18 * u}px`,
                borderRadius: 8 * u,
                background: i === 3 && f >= 22 ? "#E8F0FE" : "transparent",
                fontWeight: i === 3 ? 600 : 400,
              }}
            >
              {t}
            </div>
          ))}
        </div>
      )}
      {f < 32 && (
        <Cursor x={cx} y={cy} size={46 * u} click={click(11) + click(26)} />
      )}
      <Title
        text="不要的文件　交给它"
        x={L.cx}
        y={L.titleY}
        size={L.titleSize}
        delay={EAT_AT}
      />
      <Sequence from={LAUGH_AT} layout="none">
        <Audio
          src={staticFile("audio/laugh.mp3")}
          volume={(g) =>
            interpolate(
              g,
              [
                0,
                EAT_SCENE_FRAMES - LAUGH_AT - 24,
                EAT_SCENE_FRAMES - LAUGH_AT,
              ],
              [0.9, 0.9, 0],
              clamp,
            )
          }
        />
      </Sequence>
    </AbsoluteFill>
  );
};
