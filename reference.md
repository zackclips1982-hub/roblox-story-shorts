# Story and shot rules
Measured from successful Shorts in this genre. They are final: no further analysis is needed.

## What makes it work (measured)
- These stories run 118-167 s; aim for 75-120 s: 300-430 words. A cut every 1.1-1.5 s, so one shot for every 3-6 words, 65-95 shots.
- First words name the world: "In this town / world / school, <strange rule>." The odd thing is on screen from the first frame. No greeting, no title card.
- Narrator is a child in first person, past tense, short plain sentences, calm about terrible things. 5-9 words a sentence.
- Order: rule (0-6 s) > funny proof, 2-3 tiny examples (6-15) > what happens if you break it (15-22) > narrator and the person they love (22-35) > a detail that looks harmless (35-45) > something changes (45-60) > truth, fear, a choice (60-90) > the rule itself solves it > last line that turns the first line around.
- Plant the twist early and in plain sight. The last line is under 8 words and shown, not explained.
- Humour, then dread, then warmth. One laugh inside the scary part. Threats are suggested; no blood or injury detail.
- Dialogue: 6-12 short lines, each its own `line` with `by`, in a caption colour.
- Picture: head in the upper 40 %, caption at 67 %. Close or face for feeling, wide for a rule or a reveal, insert for the planted object. Neighbouring shots change size or angle. Bright day for jokes, `night`, `dim`, `horror` for dread, `memory` for the past, `cozy` or `sunset` for warmth.
- Every shot has movement: a pose, a walk, or a camera move.

## File format
```
{"title":"...","premise":"one sentence","seed":[the five idea strings, if used],
 "cast":{"keeper":{...own character...}},
 "lines":[{"say":"In this town,| everybody gets one lie.","mood":"calm","shots":[{shot},{shot}]},
          {"say":"She'll be home soon.","by":"dad","pause":0.3,"shots":[{shot}]}]}
```
- `|` marks a cut inside the sentence: parts = shots. `pause` = silence after the line (chosen automatically for 3.7 words a second when left out; 0.5-1.3 before or after a big moment). `mood` starts music and lasts: calm funny tense sad scary warm none. `by` = who speaks (lips move, coloured caption); `color`: pink yellow blue green purple orange.
- A shot keeps the last `set` and `light`; naming a new `set` resets `light`. Write numbers as words.

## Shot
`{"set":"street","light":"night","cam":{"shot":"close","on":0,"yaw":12},"cast":[["kid",[x,y,z],yaw,"pose","face",{options}]],"props":[["dog",[x,y,z],yaw,{options}]],"fx":["snow"],"sfx":["whoosh"]}`
- Units: a character is 5.2 tall and 4 wide with arms; stand people 2.6-3 apart. +z is toward the camera; yaw 0 faces the camera, 90 faces right.
- cast options: `to`:[x,y,z] (walks there; add `yaw`), `scale` (number or [from,to]), `then`:["face","pose"] at `when` (0-1), `wear`:{changes to clothes}, `talk`:true, `neck` (only `wrongkid`).
- cam: `shot` insert face close mid full wide huge; `on` = cast number, [a,b] for two people, or a point [x,y,z]; `yaw` (relative to where the person faces, 10-25 is best), `pitch` (negative looks up, makes them big), `move` in out left right up down still whip orbit rise shake, `cover` (visible height in units, multiplied by the person's scale), `shift`, `back`:true when the face is meant to be hidden.
- prop options: `hand`:[cast number,"ra"|"la"|"both"] puts it in a hand (pos is then an offset), `to`, `scale`, `color`, `text`, `size`, `roll`, `pitch`, `turn`, `drop`, `hop`.

## Names
- sets: class (seats z -2.95 or -6.95, x -6.4 -3.2 0 3.2 6.4) cafeteria (seats z -0.6 or -5.8, x -7.3 -5 -2.7 2.7 5 7.3) hall (school corridor with lockers, not a home) bedroom (lying in bed: pose lie at [-3.2,1.95,-5.2] with prop blanket at [-3.2,2.55,-3.3], cam yaw 0 pitch 58 shift [0,0.4,0.5]; standing x -0.5..6, z -5..4) kitchen (seats x -1.8 1.8, z -3) living (stand z 0..4) street (road x -6..6, candy shop left) porch (house front, stand z 1..8) square (clock face at [0,14.4,-18]) field forest void
- light: day sunset night snow room cozy dim horror bedtime memory
- cast: kid girl sister friend bully mom dad grandma oldman teacher mayor sheriff chef worker nurse stranger wrongkid extra1 extra2 extra3 extra4
- own character: skin hair_style(messy bob long bun ponytail curly short side oldman bowl bald none) hair hat(tophat cap police chef crown beanie witch) hat_color top top_mat(knit fabric stripes vstripes) stripe(0 or 1) collar buttons tie vest apron scarf pack pants skirt shoes face(beard blush old glasses). Colours are hex without #.
- poses: idle walk run sneak wave point pointup hold carry reach panic cheer hipsy shrug think cover cross hug talk laugh cower shake sit sitwrite sithold sitwave sitpoint sitshake sittalk siteat kneel pick lie fall jump climb dance nod no lookdown lookup lookaround
- faces: neutral smile happy laugh sad worried sweat scared shock angry rage smug closed sleep cry happycry determined tired fakesmile side awe evil
- props: note poster sign book newspaper box gift phone flashlight candle key door(open) bed blanket table desk chair pancakes(n) apple cake watch clock(hour) dog cat bird shadow(tall dark figure) bubble coin umbrella bicycle machine gravestone crack fire ball block(size,color,mat,r,glow) cylinder crawler broom ruler
- fx: snow rain leaves dust embers burst confetti smoke sparkle flicker shake flash
- sfx: whoosh pop click ding bell bong knock thud boom slam crunch creak squeak step steps boing sparkle buzz heart riser sting wind splash page glass chomp shine. ["thud",0.2,1.3] = delay, volume. One sound on most action shots, none on talking shots.

A full example is `examples/one-lie.json` (read it only if something here is unclear).
