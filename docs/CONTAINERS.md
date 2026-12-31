# Working in containers

Most work on this world needs no Unity: rooms are Python that Blender runs, and so are the pictures of them, the
checks and the tests. [`containers/`](../containers) is a machine with all of that on it. Start as many as you
like, wherever Docker runs, and throw them away after. Each has its own copy of the repository.
It was all written on a computer without Docker: whoever starts the first one is the first to try it.

```bash
docker compose -f containers/compose.yml up -d --build --scale agent=4    # four of them
docker compose -f containers/compose.yml exec --index 2 agent bash        # go into the second
docker compose -f containers/compose.yml exec --index 2 agent claude      # or talk to the agent in it
docker compose -f containers/compose.yml down -v                          # gone, and what was not pushed with it
```

In one of them:

```bash
scripts/room.sh Rain --look       # dist/look/Rain.jpg
scripts/check-rooms.py
scripts/test.sh
```

A room takes a minute or two on four cores. Give each machine 8 GB of memory (`MEMORY=12g CPUS=8` in front of
the first command for more).

To let the agent in: run `claude setup-token` on your own computer and put what it says in
`CLAUDE_CODE_OAUTH_TOKEN` in the shell you start the machines from. Whoever runs the computer that a container is
on can read it, so do not do this on one you would not log in from. To push, sign in to GitHub in there with a token that can
write to this repository and nothing else.

## What is not in there

- **Unity**, and so no bake, no look at the finished world, no compiling of the scripts that run in it: see below.
- **The way to VRChat.** Uploads are done by a person at their own computer, and no VRChat login belongs in a container.
- **What git does not have**: the SDK, the photographs in `Assets/Udurgh/Pictures`, and models that rooms fetch
  from a library at home. A room that uses `prop` with one of those is built where that can be reached.

## With Unity in it

Nobody has done this here yet. From reading (December 2026):

- [GameCI](https://game.ci/docs/docker/docker-images) publishes images of our editor for Linux, 2022.3.22f1, one that builds for
  Windows and one for Android. VRChat's SDK has libraries for Linux in it, though VRChat does not support the editor there.
- **The licence is what limits it.** A free one is for one computer at a time and three editors on it. So: a few on one computer,
  with Unity closed everywhere else. More computers need licences that are paid for.
- Each needs its own copy of the project with its own `Library`, about 10 GB, and 16 to 24 GB of memory.
- Building the world, and quick bakes on the processor, ought to work without a graphics card. Doorway pictures and
  reflections are drawn, so without one they are slow and may be wrong.
- Building for Windows has to make shaders for Direct3D on Linux. That is the likeliest thing to fail; try it early.

In this order, stopping where it fails: sign in and open the editor; import the project; **Check that it builds** for Windows,
then for Android; a quick bake; a desktop in the browser for people.

## Where to run them

| | For | Not for |
| --- | --- | --- |
| A NAS | A machine or two without Unity; keeping copies of `Library` | Bakes: too few cores |
| A computer at home | Several without Unity; two or three with it, once that works | |
| A rented Linux server with many cores | A dozen without Unity for an afternoon; a final bake | Forgetting about: set it to delete itself |
| A rented one with a graphics card | A desktop for people, true pictures | Work that only needs Blender |
