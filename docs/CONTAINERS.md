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

## On a NAS with Coder

[Coder](https://coder.com/docs) is a web page on your own server that starts and stops machines like these and lets
you into them from the browser. A **template** is the recipe, ours is [`containers/coder`](../containers/coder/main.tf),
and a **workspace** is one machine made from it. Terraform finds no fault in this template, but no Coder has run it yet.

It is worth it for agents that work on while your computer is off, and for getting at them from anywhere.
For one machine for an afternoon, the commands above are less to learn.

**What the NAS must have:** an Intel or AMD processor; Docker, with its socket within reach of Coder; and an address for
Coder that also works from inside a container. The top of the template says how. Whoever may change templates in
Coder can do anything on that NAS: let nobody in whom you would not give its password.

**What you see:** two tabs that matter. **Templates** has the recipes, **Workspaces** has your machines and whether they run.
The page of a workspace has the buttons **Claude**, **Editor** (VS Code in the browser) and **Terminal**, how much it uses,
what in it is not on GitHub yet, and **Stop**.

### Put the template in, once

Pack it, from the top of the repository, in Git Bash or on Linux:

```bash
mkdir -p dist
tar -cf dist/coder.tar -C containers/coder main.tf -C ../.. containers/Dockerfile containers/start.sh
```

- **With the web page:** **Templates > New template**, then **Upload an existing template** under the choices. Give it
  `dist/coder.tar`, call it `udurgh`, leave the rest as it is, and save.
- **Or with the command line** (`winget install Coder.Coder`; elsewhere, [their page](https://coder.com/docs/install/cli)):

  ```bash
  coder login https://coder.example.com          # yours; it opens the browser
  coder templates push udurgh -d - --yes < dist/coder.tar
  coder templates edit udurgh --default-ttl 24h  # stops by itself: the web page fills this in, this way does not
  ```

After a change to the template or the Dockerfile, pack and `push` again. Workspaces then offer to **Update**, and keep their files.

### One workspace

1. **Templates > udurgh > Create Workspace.** Give it a name, such as `agent-1`, and leave the rest. The first one
   builds the image, which takes a good while. Later ones only fetch the repository.
2. Open **Terminal**. You are in the repository, on a new branch with the workspace's name. Type `claude` and sign in: it
   gives an address to open and asks for the code from there. Leave with `/exit`. This is once for each workspace.
3. From then on use the button **Claude**. It goes on when you close the page, and the button brings you back to it. What
   you start in **Terminal** ends five minutes after you close that page.
4. **Stop** when done. The programs end; the files, the sign-in and the conversations stay. After **Start**, press **Claude**
   and type `/resume` to take up the last one.
5. **Delete**, in the menu with the three dots, removes the files too. Look at **Not on GitHub** first.

A workspace stops by itself after the hours set in the template (**Settings > Schedule > Default autostop**). Only having
its terminal or editor open puts that off. **An agent working alone does not count and is stopped with the rest**, so
give it enough hours. Changing it is for workspaces made afterwards. Putting unused ones to sleep and
clearing them away by itself is in the paid version only.

### Five for agents

Make the first one alone, so that the image is there. Then, or with **Create Workspace** four more times:

```bash
for n in 2 3 4 5; do
  coder create agent-$n --template udurgh --parameter editor=false --use-parameter-defaults --yes
done
coder list
coder ssh agent-3            # a terminal in the third, without the browser
coder stop agent-3 --yes
coder delete agent-3 --yes   # and what was not pushed with it
```

Sign in to Claude in each, and give each its own room to work on.

### Getting work out

Nothing leaves a workspace unless it is pushed. Once in each, in **Terminal**:

```bash
git config --global user.name "Your name"
git config --global user.email "the noreply address from GitHub's email settings"    # everybody can read it
git config --global credential.helper store
GIT_ASKPASS= git push -u origin HEAD     # your GitHub name, and a token for the password
```

Make the token on GitHub under **Fine-grained tokens**, for this repository only, with **Contents: Read and write**. The
workspace keeps it in a file, so an agent in there can push with it too. `GIT_ASKPASS=` is there because Coder would
otherwise answer for you. After that, tell Claude to commit and push, and make the pull request from the branch on GitHub.

### What it costs the NAS

Estimates, from the sizes of the parts and not from a running one:

| | Disk | Memory |
| --- | --- | --- |
| The image, shared by all | 3 GB | |
| Each workspace | 1.5 GB: the repository is 1.1, Claude 0.3. The editor is 0.7 more. It grows with use, and has no limit | Under 1 GB when idle or thinking |
| While it draws a room | | Several GB, up to the limit you gave it (8) |
| Five | 11 GB | 5 GB, and what the ones that draw take on top |

The limits are the most that one may take, not kept free for it. On a NAS with 16 GB, let two draw at once. A stopped
workspace costs only disk. An old image stays after an update until `docker image prune -a` on the NAS.

It does not do Unity, baking or uploading: see below.

### When it does not work

- **No workspace starts, and it says `NanoCPUs can not be set`:** some NAS systems, Synology's among them, cannot limit the processor.
  Set **Processor cores** to 0. It still lets everything else go first.
- **The image does not build:** the part that builds it does not get on with Docker's containerd image store, which newer
  Dockers may use. Copy `containers/` to the NAS, run `docker build -t udurgh:latest containers` there, and set the
  template's variable `image` to `udurgh:latest` (**Settings > Variables**, or `--variable image=udurgh:latest` at the push).
- **It stays at "Connecting":** the address in Coder's `CODER_ACCESS_URL` cannot be reached from inside the container.

## What is not in there

- **Unity**, and so no bake, no look at the finished world, no compiling of the scripts that run in it: see below.
- **The way to VRChat.** Uploads are done by a person at their own computer, and no VRChat login belongs in a container.
- **What git does not have**: the SDK, the photographs on the walls (they are on the server), and models that rooms fetch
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
| A NAS | A machine or two without Unity, more if it is a strong one ([with Coder](#on-a-nas-with-coder)); keeping copies of `Library` | Bakes: too few cores |
| A computer at home | Several without Unity; two or three with it, once that works | |
| A rented Linux server with many cores | A dozen without Unity for an afternoon; a final bake | Forgetting about: set it to delete itself |
| A rented one with a graphics card | A desktop for people, true pictures | Work that only needs Blender |
