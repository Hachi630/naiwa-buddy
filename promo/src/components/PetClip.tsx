import React from "react";
import { Img, staticFile, useCurrentFrame } from "remotion";
import { CLIPS } from "../clipsMeta";
import { PET_PX } from "../theme";

export type PetClipProps = {
  clip: string;
  /** 脚踩的位置（画面像素） */
  x: number;
  y: number;
  /** 奶蛙身体显示多高（像素） */
  height: number;
  /** 本段第 0 帧对应素材的第几帧 */
  startAt?: number;
  rate?: number;
  loop?: boolean;
  /** 直接指定素材帧（优先） */
  frame?: number;
  style?: React.CSSProperties;
};

export const clipFrame = (clip: string, f: number, loop = false) => {
  const n = CLIPS[clip].frames;
  const i = Math.floor(f);
  return loop ? ((i % n) + n) % n : Math.max(0, Math.min(n - 1, i));
};

/** 把素材里的点（嘴巴等）换算成画面坐标 */
export const clipPoint = (
  clip: string,
  x: number,
  y: number,
  height: number,
  px: number,
  py: number,
) => {
  const m = CLIPS[clip];
  const s = height / PET_PX;
  return { x: x - m.footX * s + px * s, y: y - m.footY * s + py * s };
};

export const PetClip: React.FC<PetClipProps> = ({
  clip,
  x,
  y,
  height,
  startAt = 0,
  rate = 1,
  loop = false,
  frame,
  style,
}) => {
  const local = useCurrentFrame();
  const m = CLIPS[clip];
  const s = height / PET_PX;
  const f = clipFrame(clip, frame ?? startAt + local * rate, loop);
  return (
    <Img
      src={staticFile(`clips/${clip}/${String(f).padStart(4, "0")}.webp`)}
      style={{
        position: "absolute",
        left: x - m.footX * s,
        top: y - m.footY * s,
        width: m.width * s,
        height: m.height * s,
        ...style,
      }}
    />
  );
};
