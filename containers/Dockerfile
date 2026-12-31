# A machine to work on this world with, less Unity: rooms are built and drawn, checks and tests run.
# How to use it, and what it cannot do: docs/CONTAINERS.md
FROM mcr.microsoft.com/dotnet/sdk:11.0

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ca-certificates curl git jq less openssh-client python3 ripgrep tini tmux \
      libxrender1 libxi6 libxkbcommon0 libsm6 libgl1 libegl1 \
 && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /uvx /usr/local/bin/
COPY start.sh /usr/local/bin/start

# Ubuntu's images come with somebody called ubuntu who has this number.
RUN userdel -r ubuntu 2>/dev/null || true; useradd -m -u 1000 -s /bin/bash dev && mkdir /work /opt/uv && chown dev /work /opt/uv && chmod 755 /usr/local/bin/start
USER dev
WORKDIR /work

# Blender, as a Python module. A third of a gigabyte that nobody waits for again. Not in the home folder, which
# Coder keeps apart for every workspace: this is the same for all.
ENV UV_CACHE_DIR=/opt/uv/cache UV_PYTHON_INSTALL_DIR=/opt/uv/python
RUN uv run --no-project --python 3.11 --with "bpy==5.0.1" python -c "import bpy; print(bpy.app.version_string)"

# Claude Code. Build with --build-arg AGENT=no to leave it out.
ARG AGENT=yes
RUN if [ "$AGENT" = yes ]; then curl -fsSL https://claude.ai/install.sh | bash; fi
ENV PATH="/home/dev/.local/bin:$PATH"

ENTRYPOINT ["tini", "--", "start"]
CMD ["sleep", "infinity"]
