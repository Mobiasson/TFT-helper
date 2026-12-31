# TFT Item Helper

A companion window for Teamfight Tactics (TFT) on Windows. It reads the game from your screen and suggests items, augments, boards and what to do this round.

> **This project is vibe coded.** The code was written with AI (Claude) from my ideas and testing. Expect rough edges, and use it at your own risk.

## Why

Looking things up in the middle of a match takes too long. This keeps the advice in one small window beside the game.

## What it does

- Shows which items you can craft and who should carry them
- Suggests comps, augments and when to level or roll
- Keeps an eye on the other players' boards
- Can record a match, so you can find mistakes afterwards. Recordings stay on your PC.

It only looks at the screen and at mouse clicks inside the TFT window. It does not read game memory or send any input to the game.

## Run it

1. Install [Python 3.10 or newer](https://www.python.org/downloads/).
2. Download and start `TFT-Helper.bat`. The first start installs what it needs and takes a few minutes.

The source code is in `kod`. The built-in comps and tiers are for set 19, patch 19.2b, and get outdated as the game changes.

## Credits

The advice builds on public guides and data from MetaTFT, TFT Academy, Sologesang and others. The sources are named in the code.

TFT Item Helper isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
