import { Composition, Folder } from "remotion";
import { NaiwaPromo, PROMO_FRAMES } from "./NaiwaPromo";
import { Balloon } from "./scenes/Balloon";
import { CloseUp } from "./scenes/CloseUp";
import { EAT_SCENE_FRAMES, EatFile } from "./scenes/EatFile";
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

// 每段场景单独预览用（有的场景带可选参数，所以类型放宽）
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const scenes: { id: string; component: React.FC<any>; frames: number }[] = [
  { id: "S02-Entrance", component: Entrance, frames: 95 },
  { id: "S03-CloseUp", component: CloseUp, frames: 130 },
  { id: "S04-EyesFollow", component: EyesFollow, frames: 120 },
  { id: "S05-EatFile", component: EatFile, frames: EAT_SCENE_FRAMES },
  { id: "S06-Outfits", component: Outfits, frames: 120 },
  { id: "S07-Balloon", component: Balloon, frames: 138 },
  { id: "S04b-Follow", component: Follow, frames: FOLLOW_FRAMES },
  { id: "S05b-Feed", component: Feed, frames: FEED_FRAMES },
  { id: "S05c-Poses", component: Poses, frames: POSES_FRAMES },
  { id: "S10-OneMoreThing", component: OneMoreThing, frames: 75 },
  { id: "S11-RedNinja", component: RedNinja, frames: 150 },
  { id: "S11b-NextUp", component: NextUp, frames: NEXTUP_FRAMES },
  { id: "S12-Ending", component: Ending, frames: 110 },
];

export const RemotionRoot: React.FC = () => (
  <>
    <Composition
      id="NaiwaPromo"
      component={NaiwaPromo}
      width={1920}
      height={1080}
      fps={30}
      durationInFrames={PROMO_FRAMES}
    />
    <Composition
      id="NaiwaPromoVertical"
      component={NaiwaPromo}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={PROMO_FRAMES}
    />
    <Folder name="Scenes">
      {scenes.map((s) => (
        <Composition
          key={s.id}
          id={s.id}
          component={s.component}
          width={1920}
          height={1080}
          fps={30}
          durationInFrames={s.frames}
        />
      ))}
    </Folder>
  </>
);
