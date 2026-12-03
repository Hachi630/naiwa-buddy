import { Composition, Folder } from "remotion";
import { NaiwaPromo, NaiwaPromoVertical } from "./NaiwaPromo";
import { Balloon } from "./scenes/Balloon";
import { CloseUp } from "./scenes/CloseUp";
import { EatFile } from "./scenes/EatFile";
import { Ending } from "./scenes/Ending";
import { Entrance } from "./scenes/Entrance";
import { EyesFollow } from "./scenes/EyesFollow";
import { Moods } from "./scenes/Moods";
import { OneMoreThing } from "./scenes/OneMoreThing";
import { Opening } from "./scenes/Opening";
import { Outfits } from "./scenes/Outfits";
import { RedNinja } from "./scenes/RedNinja";
import { Tools } from "./scenes/Tools";

const scenes = [
  { id: "S01-Opening", component: Opening, frames: 240 },
  { id: "S02-Entrance", component: Entrance, frames: 150 },
  { id: "S03-CloseUp", component: CloseUp, frames: 210 },
  { id: "S04-EyesFollow", component: EyesFollow, frames: 180 },
  { id: "S05-EatFile", component: EatFile, frames: 210 },
  { id: "S06-Outfits", component: Outfits, frames: 150 },
  { id: "S07-Balloon", component: Balloon, frames: 180 },
  { id: "S08-Tools", component: Tools, frames: 240 },
  { id: "S09-Moods", component: Moods, frames: 180 },
  { id: "S10-OneMoreThing", component: OneMoreThing, frames: 120 },
  { id: "S11-RedNinja", component: RedNinja, frames: 240 },
  { id: "S12-Ending", component: Ending, frames: 150 },
];

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="NaiwaPromo" component={NaiwaPromo} width={1920} height={1080} fps={30} durationInFrames={2250} />
    <Composition id="NaiwaPromoVertical" component={NaiwaPromoVertical} width={1080} height={1920} fps={30} durationInFrames={900} />
    <Folder name="Scenes">
      {scenes.map((s) => (
        <Composition key={s.id} id={s.id} component={s.component} width={1920} height={1080} fps={30} durationInFrames={s.frames} />
      ))}
    </Folder>
  </>
);
