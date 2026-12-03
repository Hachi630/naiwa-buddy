import React from "react";
import { Series } from "remotion";
import { Music, MusicSegment } from "./components/Music";
import { Balloon } from "./scenes/Balloon";
import { CloseUp } from "./scenes/CloseUp";
import {
  EAT_SCENE_FRAMES,
  EatFile,
  LAUGH_AT,
  LAUGH_FRAMES,
} from "./scenes/EatFile";
import { Ending } from "./scenes/Ending";
import { Entrance } from "./scenes/Entrance";
import { EyesFollow } from "./scenes/EyesFollow";
import { Feed, FEED_FRAMES } from "./scenes/Feed";
import { Follow, FOLLOW_FRAMES } from "./scenes/Follow";
import { Poses, POSES_FRAMES } from "./scenes/Poses";
import { OneMoreThing } from "./scenes/OneMoreThing";
import { NextUp, NEXTUP_FRAMES } from "./scenes/NextUp";
import { Outfits } from "./scenes/Outfits";
import { RedNinja } from "./scenes/RedNinja";

/** 一段场景：多长、画什么。横版和竖版用同一套（每段自己会按横竖排版） */
type Scene = { key: string; name: string; frames: number; el: React.ReactNode };

// 不知火蛙那段：第 10 帧放"嘎嘎滴拉下"
const NINJA_VOICE_AT = 10;
const NINJA_VOICE_LEN = 48;

export const SCENES: Scene[] = [
  { key: "entrance", name: "出场", frames: 95, el: <Entrance /> },
  { key: "closeup", name: "特写", frames: 130, el: <CloseUp /> },
  { key: "eyes", name: "眼珠跟着鼠标", frames: 120, el: <EyesFollow /> },
  { key: "follow", name: "跟着你走", frames: FOLLOW_FRAMES, el: <Follow /> },
  { key: "eat", name: "吃文件", frames: EAT_SCENE_FRAMES, el: <EatFile /> },
  { key: "feed", name: "喂食", frames: FEED_FRAMES, el: <Feed /> },
  { key: "poses", name: "摆姿势", frames: POSES_FRAMES, el: <Poses /> },
  { key: "outfits", name: "换装", frames: 6 * 14 + 36, el: <Outfits /> }, // 6 套各 14 帧，最后小猫版多停一会儿
  { key: "balloon", name: "气球", frames: 138, el: <Balloon /> },
  { key: "onemore", name: "还有一件事", frames: 75, el: <OneMoreThing /> },
  {
    key: "ninja",
    name: "不知火蛙",
    frames: 150,
    el: <RedNinja duration={150} />,
  },
  { key: "nextup", name: "下一个更新", frames: NEXTUP_FRAMES, el: <NextUp /> },
  { key: "ending", name: "结尾", frames: 110, el: <Ending duration={110} /> },
];

export const PROMO_FRAMES = SCENES.reduce((n, s) => n + s.frames, 0);

const starts = () => {
  const out: Record<string, number> = {};
  let t = 0;
  for (const s of SCENES) {
    out[s.key] = t;
    t += s.frames;
  }
  return out;
};

/** 背景音乐：一开头就有；"还有一件事"静音；不知火蛙从曲子最热闹的一段（92 秒）重新进来。
 *  笑声和"嘎嘎滴拉下"时音乐自动压低。 */
const musicPlan = (at: Record<string, number>): MusicSegment[] => [
  { from: 0, dur: at.onemore + 2, startSec: 0, fadeIn: 4, fadeOut: 12 },
  {
    from: at.ninja,
    dur: PROMO_FRAMES - at.ninja,
    startSec: 92,
    fadeIn: 6,
    fadeOut: 36,
  },
];

/** 横版、竖版都用这一个（竖版只是画面尺寸不同） */
export const NaiwaPromo: React.FC = () => {
  const at = starts();
  const duck: [number, number][] = [
    [at.eat + LAUGH_AT, at.eat + LAUGH_AT + LAUGH_FRAMES],
    [at.ninja + NINJA_VOICE_AT, at.ninja + NINJA_VOICE_AT + NINJA_VOICE_LEN],
  ];
  return (
    <>
      <Music segments={musicPlan(at)} duck={duck} />
      <Series>
        {SCENES.map((s) => (
          <Series.Sequence
            key={s.key}
            name={s.name}
            durationInFrames={s.frames}
          >
            {s.el}
          </Series.Sequence>
        ))}
      </Series>
    </>
  );
};
