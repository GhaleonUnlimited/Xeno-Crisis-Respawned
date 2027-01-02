# Xeno Crisis Respawned (Dreamcast)

An unofficial fan patch. This repository has no game data: you need your own dump of the game. Not affiliated with Bitmap Bureau.

```
Xeno Crisis Respawned (Dreamcast patch)

Apply to Track 21 (the data track) of your own BIN/CUE dump:
  Xeno Crisis (USA, Japan) (En,Ja,Fr,De,Es,It,Nl,Pt) (Unl) (Track 21).bin

  Original: 11,324,880 bytes, CRC32 53A24F83, MD5 09f1d92b23422f4b08037f4442242342
  Patched:  11,324,880 bytes, CRC32 3BCBA1D8, MD5 ca65b9436b785b5658614ba6d5bcd6b2

Use ONE of the two patch files (both give the same result):
  XenoCrisisRespawned-Track21.ips      (Lunar IPS, Floating IPS, etc.)
  XenoCrisisRespawned-Track21.xdelta   (xdelta3, Delta Patcher, etc.)

Keep the original file name so your .cue still finds the track.
The other 20 tracks are unchanged.

Changes (all on by default):
  - Main gun ammo never runs out (special weapon timers unchanged)
  - Shotgun pickups are replaced by the spread gun
  - Title music repeats as soon as the song ends
  - BFG pickups are replaced by the Vulcan cannon
  - Default controls: 6 BUTTON #2 (an existing save may keep your old setting)
  - Hold roll and release to cancel a roll
  - Diagonal rolls into a wall slide along it
  - 2 players: partner revive also works in boss rooms
  - Ceiling-drop shadows have a white rim so they show on dark floors
  - Pod enemies rising from the floor have a white ring on the ground as a warning
  - Lab room with two pods: the left pod is now solid like the right one

  - Shop: the ammo upgrade is now the Vulcan for 15 dog tags. You hold it until you use it:
    pause, then press A. One per player; it can be bought again after use
  - Shop: new +10s item adds 10 seconds to every special gun for the rest of the game;
    can be bought three times (30 dog tags each time)
  - Shop: EXIT button has no gray background
  - Rotating turrets: the firing sound lasts about half a second longer
  - Title screen: "RESPAWNED" under the logo and a GhaleonUnlimited 2027 credit
  - Marine select: John Marsh and Sarah Ridley are named (1 and 2 players)
  - Shop status shows a new POWER UP TIME row
  - The hack is credited in the game credits
  - Homing gun fires twice as many shots
  - Area 1 boss leaves wider gaps between its bullets on Hard (a little narrower on Extreme), evenly spaced
  - John Marsh starts with a Vulcan in hand to use from the pause screen; Sarah Ridley starts
    one speed step faster than before (top speed, so the shop sells her no more). Marine select says so
  - The knife swing comes out faster (its wind-up frame is gone)
  - Rescuing a person gives one extra dog tag, shown with a flickering icon
  - Options: PATREON NAMES on/off hides the names over people to rescue (not saved)
  - Looping music restarts by itself if the disc drive stops playing it
  - Marine colors: on marine select press up/down to choose green, blue, pink, purple,
    red or yellow (each player separately; not saved)
  - Options: VIDEO FILTER = OFF / SCANLINES / CRT (not saved). CRT is scanlines plus
    darkened edges and rounded corners.
  - Options: ENEMY CIRCLES = ON / OFF: white warning circles under enemies that drop from
    the ceiling or rise from the floor (on by default; not saved)
  - Options rows can be changed with left/right as well as the button
  - A rescued hostage sometimes heals a hurt marine by one point instead of giving a dog
    tag: 1 in 3 on Easy, 1 in 5 on Hard, 1 in 10 on Extreme

Extreme (new third difficulty, picked in Options > Difficulty; the choice is not saved, so
pick it again after power-off). Hard rules, plus:
  - No health drops at all (a rescued hostage can still leave one)
  - Grenade power cannot be bought
  - Area 2 boss fires three bullets all fight and is about 27% faster
  - Area 1 boss spawns three aliens instead of two
  - Area 4 boss fires its circle orbs at the fastest pace, spins its three spheres 20% faster, spawns round aliens in its later orb phases, and fires green orbs twice as often
  - Area 6 boss brings out three turrets instead of one
  - Area 5 boss brings out its target at 75% health, moves it 20% faster, and shoots about 13% more
  - Rolling does not protect you from hits
  - No continues, and the shop will not sell one
  - Shield troopers and single-shot turrets fire 20% more often
  - The title and Options screens turn deep purple
  - Area 3 ends with a boss: Death Viper, much faster than in area 2 (about 50% over Hard), with
    10% more health, four bullets from its head from the start, and the area 2 boss music

Euro Extreme (fourth difficulty): Extreme, except the grenade button swings the knife
instead of throwing a grenade, and the title screen turns gray.
```

KallistiOS-license.txt: license notice for the library the game is built with.

## Source

The Python scripts in `source/` build the patch from your own dump (needs Python and Pillow). Edit the folder paths at the top of the scripts, then run `python build.py`.
