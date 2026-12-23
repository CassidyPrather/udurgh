# Adding to los petit usagi

You do not need to know Unity, Git, or what a vertex is. Someone else, or an agent, does the part you don't.

## Ways in

1. **Say it.** Post in the Discord channel, or open an issue. What is it, where does it go, what happens when
   somebody touches it?
2. **Hand over a model.** Any of `.glb .gltf .fbx .obj`, textures with it. Discord channel, or a pull request that
   adds a folder to [`Inbox/`](Inbox/README.md). On GitHub's website: open the folder, **Add file**,
   **Upload files**, drag, **Propose changes**.
3. **Take a room.** Doors L2-01 to L2-12 are vacant. [docs/ROOMS.md](docs/ROOMS.md): start from a script or
   from Unity.
4. **Fix something.** Anything in here is yours to change by pull request.

## Rules

- **It has to be yours to give.** Made by you, or CC0, or a licence that allows putting it in a public
  repository. Nothing bought from a store: buying it almost never allows that. Every file from somewhere else
  gets a line in [CREDITS.md](CREDITS.md).
- **Stay in your room's folder.** Shared things (`Core/`, `Shared/`) change in a pull request of their own,
  because they change everybody's room.
- **Somebody's room is theirs.** `by` in its `room.json` says whose. Ask before redecorating.
- **It must stay fast.** The budgets are in [docs/DESIGN.md](docs/DESIGN.md#budgets) and
  `scripts/check-rooms.py` holds you to them. Too heavy is fine for a first go: say so and someone will tidy it.
- No faces, addresses or private details of real people.

## A pull request

```bash
scripts/check-meta.sh           # Unity only: every file has its .meta
scripts/check-rooms.py          # doors, budgets, words, textures
```

CI runs the same two. It cannot run Unity, so say whether you have seen it in the editor, and put a picture in.
A merge to `main` does not change the world people are in; an upload does
([docs/BAKING.md](docs/BAKING.md#uploading)).

If two branches disagree about something under a `Generated/` folder, take either side and build that room
again. Nothing in there is written by hand.
