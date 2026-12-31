# los petit usagi

![The commons](docs/pictures/commons.jpg)

A shared home world for VRChat. Everybody starts the game in the same place, and everybody can add to it.
(Udurgh is the name of the project. The world is called los petit usagi, or there will be a riot.)

- [Start VRChat here](#start-vrchat-here)
- [What is in it](#what-is-in-it)
- [Add something](#add-something)
- [Build it](#build-it)

## Start VRChat here

You need to be in [the group](https://vrchat.com/home/group/grp_7c1a76f2-af9d-4a54-8995-6d89a9a8b9e4). Then do this once, on PC:

1. In Steam, right-click **VRChat**, then **Properties**, then **General**.
2. Paste this whole line, quotes included, into **Launch Options**:

   ```text
   "vrchat://launch?ref=vrchat.com&id=wrld_6e04da1e-d7f2-45b5-96b2-68136d21bbd0:usagi~group(grp_7c1a76f2-af9d-4a54-8995-6d89a9a8b9e4)~groupAccessType(plus)~region(us)"
   ```

3. Start VRChat from Steam. You arrive in the shared instance instead of your own home.

If you already have launch options, put a space and this line after them. To go back, delete it.

| You have | Do this |
| --- | --- |
| Steam, desktop or VR | The steps above |
| The Meta PC app, or no Steam | Double-click [`scripts/los-petit-usagi.url`](scripts/los-petit-usagi.url), or make a shortcut to the same line, and start the game with that |
| Quest, Pico, Android, iOS | These have no launch options. Join from the group's page, or a friend |
| Any of them, as a second best | Open the world's page in the game and choose **Set as Home**. You then start in a copy of your own, not with everyone |

Choose where in the world you arrive: each room has a small **mat with a rabbit on it**. Step up to it and
use it, and that is where you appear from then on. Use it again to forget it.

To arrive anywhere else, pick up the small **round mat** that lies where you arrive, carry it there and put it down.
You will face the way you were facing. A place that no longer has a floor, or is outside the room, is not used: you arrive at the
room's door instead.

Respawning takes you to where you arrive. Respawning when you are already in that room takes you to the commons.

The brass switches in the commons change the world for you alone, and are kept for your next visit: solid furniture and
seats (both off until you turn them on), how loud the rooms are, whether you see through the doors, and whether you arrive
straight in or **on the doorstep**: a small room of your own with a mirror, where nobody sees you until you open the door.

Any room can be **bolted** from inside, with the bolt by its door. Nobody else can then get in, see in or hear you, and whoever
lives there arrives in the commons. It opens by itself when the last of you has left.

### If you do not arrive

- **You are in the world, but nobody else is**: you may be in a copy of your own. A board by the way in says so if it
  can tell. Start VRChat with the line above, or join from the group's page.
- **"Instance is closed" or you land in your normal home**: the group may not let you open an instance of this kind.
  Open the group's page in the game, **New instance**, this world, **Group+**. The next person's launch line will not find
  that one, because VRChat gives a new instance a name of its own; join through the group that day.
- **You used an older line**: until 2026-12-28 it said `groupAccessType(members)`, which is another instance. Everybody needs
  the same line to meet.
- **Never press Close Instance on it.** People report that VRChat then refuses that name for a week or more.
  Let it empty by itself. If it happens, change `usagi` in the line to another word and tell everybody.
- **After an update** people already inside stay in the old version. Once everybody has left, the next person
  in gets the new one.

VRChat documents group instances but not this way of naming one. It works all the same: on 2026-12-27 the first launch of the
day opened the instance by itself.

### For whoever runs the group

Members need the permission to **create Group+ instances**, or only officers can open the door each day. Group+ lets in
the friends of whoever is inside as well as the group. Everything else the world needs is in the world.

## What is in it

A round commons, a kitchen, and rooms behind numbered doors on two galleries. The doors
are open: look through one and you see the room, walk through and you are in it.

![The hall, the rooms in the order of their doors, and last the inside of a letterbox](docs/pictures/rooms.jpg)

| Door | Room | For |
| --- | --- | --- |
| L1-02 | The picture house: put on a YouTube link and every screen in the building shows it | everyone |
| L1-03 | The Hallowing Wood: a corner of [Cor's own world](https://github.com/CorVous/Hallowing-Wood) | Cor |
| L1-04 | The cat tower, life size if you are the cat | Nimblecat |
| L1-05 | The burrow, and its kitchen. There is a frying pan in it | Kulvar |
| L1-06 | Dinner for a 2014 Honda Accord. Feed it | everyone |
| L1-07 | I just like rain | Milane |
| L1-08 | Ceri's moon. There is a tunnel | Ceri |
| L1-09 | Cor's nest | Cor |
| L1-10 | Pixel's office. The pool is through there | Pixel |
| L1-11 | Alien bloom | Cor |
| L1-12 | Thirty-nine, for Hatsune Miku | Ceri |
| L2-04 | Pink Hill Zone: a corner of Cor's floating island | Cassidy |
| L2-05 | The Keelhouse | Cassidy |
| L2-06 | A winter cottage, with a map of the building that lights up where somebody is. Never who | SillyMe |
| L2-07 | A bunker, with a tank in its garage | Rita |
| L2-08 | The inside of a toy arena, and some furniture that has seen better days | HermitBounce |
| No door | Inside the letterbox of 108 | Wist |
| No door | In the walls. Look for the mouse holes: there are four | Fratal |
| No door | The big walk: the beach in the big picture as you come in, and the bush behind it. Jump into the picture | Ceri |
| No door | Staff only: what wants testing, what is open on GitHub, and what the world is made of. The small button in the lift | everyone |
| L1-01, and the rest of L2 | Vacant. One of these is yours | you |

The apartment that was here is a world of its own again, [Familiar September](https://vrchat.com/home/world/wrld_6d4d49e1-07ca-4cd1-9f99-a53dc61ab384).
There is a way to it in the building, for whoever finds it.

On a Quest or a phone [some doors may be shut](docs/ROOMS.md#what-quest-goes-without), when all of it is more than those can
download.

Touch things. Nearly everything answers a hand, a foot, or something thrown: glass breaks and mends, windows
fog and can be drawn on, kettles pour and put out candles, darts stick, cups clink, lamps swing. Props that
other people's avatars carry work too, because all of it listens for
[VRChat's standard contact tags](https://creators.vrchat.com/common-components/contacts/).
Things also break, burn and freeze: a frying pan takes a window out, a pin only cracks it, a match does for the winter tree and
water saves it. One switch in the commons puts everything back.
Upstairs, one door is ajar. Don't look at that.

The games in the commons can be played: five arcade machines and a claw machine, chess, draughts, pool and darts. Click
one to start. On the arcade machines, walk to steer and use is the button; jump, or walk off, to stop. The claw machine
is played with the claw. Reach through the glass instead, and somebody will want a word.

The board by the entrance says who lives behind which door. The **intercoms** speak to the whole building: click one,
wait for the four bells, and talk; click again, or walk away, to stop.

By the café is a **board that takes requests**: click the slip under it, write, press enter. Give it a link to a world on
vrchat.com instead and a portal there opens in the arch beside it. The worlds that are waiting are listed next to it: click
one, or turn the globe for the next.
Writing needs **Allow Untrusted URLs** in VRChat's settings. Reading does not, as long as one person there has it on.
What it says is kept on [a small server](server/README.md), where anybody can add to it.

## Add something

Any of these is a real way to contribute. Only the last needs Unity.

| You can | Do |
| --- | --- |
| Describe it | Post in the Discord channel, or [open an issue](https://github.com/CassidyPrather/udurgh/issues/new/choose). A sentence and a picture is plenty |
| Model it, in anything | Put the files in [`Inbox/`](Inbox/README.md) by pull request, or post them in the Discord channel |
| Hang a photograph | Send it to whoever looks after the server, and say which room. It [hangs there](server/README.md#what-hangs-on-the-walls) without an upload, and is not in this repository. Ask the people in it first |
| Write Python, or have an agent do it | Make a room as a script: [docs/ROOMS.md](docs/ROOMS.md). It renders you pictures; no Unity |
| Use Unity | Open the project and dress a room by hand: [docs/ROOMS.md](docs/ROOMS.md#in-unity) |

[CONTRIBUTING.md](CONTRIBUTING.md) has the few rules, and [docs/DESIGN.md](docs/DESIGN.md) the taste.

## Build it

Needs Unity 2022.3.22f1 with a VRChat package manager ([ALCOM](https://vrc-get.anatawa12.com/en/alcom/) or
the Creator Companion). Add the [Light Volumes listing](https://redsim.github.io/vpmlisting/) to it once.

```bash
git clone https://github.com/CassidyPrather/udurgh && cd udurgh
scripts/setup-git.sh            # hooks and filters, once
# open the folder in your package manager, let it resolve, open it in Unity, then close it
scripts/world.sh --glim         # builds every room, puts the world together, bakes its light
```

Then open `Assets/Udurgh/World/LosPetitUsagi.unity` and press Play. That scene is made by the script; it is
not in git and nothing done to it by hand is kept.

| | |
| --- | --- |
| `Assets/Udurgh/Rooms/<Id>/` | One folder to a room. Two people in two rooms never touch the same file |
| `Art/rooms/<Id>.py` | What most rooms are written in |
| `Assets/Udurgh/Core/` | Behaviours, shaders and editor tools shared by all of them |
| `Assets/ARC/`, `Assets/Scenes/Carre_Commons.unity` | Pixel's building |
| [docs/RIG.md](docs/RIG.md) | Every word that gives a thing behaviour |
| [docs/BAKING.md](docs/BAKING.md) | Light, the bake machine, uploading |
| [docs/CONTAINERS.md](docs/CONTAINERS.md) | Working on it in containers, one or many |
| [docs/OTHER_PLATFORMS.md](docs/OTHER_PLATFORMS.md) | What carries over to BasisVR and what does not |

## Legal

Copyright 2026 Cassidy Prather and contributors. [AGPL-3.0](LICENSE) unless [CREDITS.md](CREDITS.md) says
otherwise about a file, with an exception for linking with Unity and the VRChat SDK in
[LICENSE_ADDENDUM](LICENSE_ADDENDUM).

AI was used: Claude wrote most of the code and made most of the rooms, on Pixel's building, from what the
people it is for asked for.
