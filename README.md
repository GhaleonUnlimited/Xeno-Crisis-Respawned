# Xeno Crisis Respawned (Dreamcast)

An unofficial fan patch. This repository has no game data: you need your own dump of the game. Not affiliated with Bitmap Bureau.

```

Apply to Track 21 (the data track) of your own BIN/CUE dump:
  Xeno Crisis (USA, Japan) (En,Ja,Fr,De,Es,It,Nl,Pt) (Unl) (Track 21).bin

  Original: 11,324,880 bytes, CRC32 53A24F83, MD5 09f1d92b23422f4b08037f4442242342
  Patched:  11,324,880 bytes, CRC32 3C6ED629, MD5 da48feb16151a57cec5a5203fa403029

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
    can be bought twice (30 dog tags each time)
  - Shop: EXIT button has no gray background
  - Rotating turrets: the firing sound lasts about half a second longer
  - Title screen: "RESPAWNED" under the logo and a GhaleonUnlimited 2026 credit
  - Marine select: John Marsh and Sarah Ridley are named (1 and 2 players)
  - Homing gun fires twice as many shots
  - Rescuing a person gives one extra dog tag, shown with a flickering icon
  - Options: PATREON NAMES on/off hides the names over people to rescue (not saved)
  - Looping music restarts by itself if the disc drive stops playing it
  - Marine colors: on marine select press up/down to choose green, blue, pink, purple,
    red or yellow (each player separately; not saved)
  - Options: VIDEO FILTER = OFF / SCANLINES / CRT / COMPOSITE / SCAN+COMP / CRT+COMP
    (not saved). CRT is scanlines plus darkened edges and rounded corners. COMPOSITE
    softens the picture with texture filtering; many emulators do not show it.

Ultra Hard (new third difficulty, picked in Options > Difficulty; the choice is not saved, so
pick it again after power-off). Hard rules, plus:
  - No big health drops
  - Rolling is disabled
  - Area 3 ends with a boss: Death Viper, about 30% faster than in area 2
  - Area 6 boss summons two turrets at a time instead of one

KallistiOS-license.txt: license notice for the library the game is built with.

```

## Source

The Python scripts in `source/` build the patch from your own dump (needs Python and Pillow). Edit the folder paths at the top of the scripts, then run `python build.py`.
