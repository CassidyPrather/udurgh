# Working in containers

Most work on this world needs no Unity: rooms are Python that Blender runs, and so are the pictures of them, the
checks and the tests. [`containers/`](../containers) is a machine with all of that on it. Start as many as you
like, wherever Docker runs, and throw them away after. Each has its own copy of the repository.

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

- **Unity**, and so no bake, no look at the finished world, no compiling of the scripts that run in it. The licence
  is why: a free one is for one computer at a time, and has to be signed in to by a person.
- **The way to VRChat.** Uploads are done by a person at their own computer, and no VRChat login belongs in a container.
- **What git does not have**: the SDK, the photographs in `Assets/Udurgh/Pictures`, and models that rooms fetch
  from a library at home. A room that uses `prop` with one of those is built where that can be reached.
