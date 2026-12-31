# The machine of containers/Dockerfile as a Coder template: https://coder.com. How to use it: docs/CONTAINERS.md
#
# What the computer that Coder runs on must have:
#   - Docker, on Linux and an Intel or AMD processor. There is no Blender 5.0.1 module for ARM on Linux.
#   - Its socket within reach of Coder, whose provisioner starts the machines through it. With Coder itself in a
#     container that is `-v /var/run/docker.sock:/var/run/docker.sock` and `--group-add` with the number of the
#     group that owns the socket. Whoever may change templates then has that whole computer. The machines made
#     here do not get the socket.
#   - An access URL (CODER_ACCESS_URL) that can be reached from inside a container, not only from your desk.
#   - The internet, for the image and for the two providers and the module below.
#
# Pack it with the Dockerfile, from the top of the repository:
#   tar -cf dist/coder.tar -C containers/coder main.tf -C ../.. containers/Dockerfile containers/start.sh

terraform {
  required_providers {
    coder = {
      source  = "coder/coder"
      version = "~> 2.19"
    }
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 4.7"
    }
  }
}

variable "image" {
  description = "An image that is already there, or that can be pulled, such as udurgh:latest. Empty: build it from the Dockerfile."
  type        = string
  default     = ""
}

variable "docker_socket" {
  description = "Where Docker listens, if not in the usual place, such as unix:///run/user/1000/docker.sock"
  type        = string
  default     = ""
}

provider "docker" {
  host = var.docker_socket != "" ? var.docker_socket : null
}

data "coder_provisioner" "me" {}
data "coder_workspace" "me" {}
data "coder_workspace_owner" "me" {}

data "coder_parameter" "cpu" {
  name         = "cpu"
  display_name = "Processor cores"
  description  = "The most it may use. 0 is no limit, for a NAS that cannot set one (Synology says: NanoCPUs can not be set)."
  type         = "number"
  default      = "2"
  mutable      = true
  order        = 1
  validation {
    min = 0
    max = 64
  }
}

data "coder_parameter" "memory" {
  name         = "memory"
  display_name = "Memory (GB)"
  description  = "The most it may use. Drawing a room wants 8."
  type         = "number"
  default      = "8"
  mutable      = true
  order        = 2
  validation {
    min = 2
    max = 64
  }
}

data "coder_parameter" "editor" {
  name         = "editor"
  display_name = "Code editor in the browser"
  description  = "Costs a download the first time, and some disk and memory. An agent does not need it."
  type         = "bool"
  default      = "true"
  mutable      = true
  order        = 3
}

data "coder_parameter" "branch" {
  name         = "branch"
  display_name = "Start from branch"
  description  = "Looked at once, when the workspace is made. Work goes on a new branch with the workspace's name."
  type         = "string"
  default      = "main"
  mutable      = false
  order        = 4
}

locals {
  home = "/home/dev"
  repo = "${local.home}/udurgh"

  # In a folder of their own: everything beside main.tf, Terraform's own downloads too, would be sent to Docker.
  context = "${path.module}/containers"
  sources = fileset(local.context, "{Dockerfile,start.sh}")
  version = substr(sha1(join("", [for f in local.sources : filesha1("${local.context}/${f}")])), 0, 12)
}

# One image for all the workspaces. It stays when they go, so that the next one does not wait for it.
resource "docker_image" "udurgh" {
  name         = var.image != "" ? var.image : "udurgh:${local.version}"
  keep_locally = true

  dynamic "build" {
    for_each = var.image == "" ? [local.context] : []
    content {
      context = build.value
    }
  }

  lifecycle {
    precondition {
      condition     = var.image != "" || length(local.sources) == 2
      error_message = "containers/Dockerfile and containers/start.sh have to be packed with main.tf, or the variable 'image' set."
    }
    precondition {
      condition     = data.coder_provisioner.me.arch == "amd64"
      error_message = "This needs an Intel or AMD processor: Blender's Python module is not made for ARM on Linux."
    }
  }
}

resource "coder_agent" "main" {
  arch = data.coder_provisioner.me.arch
  os   = "linux"
  dir  = local.repo

  # Whoever works in there, agents too, does not get at the owner's keys and GitHub login in Coder.
  api_key_scope = "no_user_data"

  env = {
    UDURGH_BRANCH = data.coder_parameter.branch.value
  }

  # Nobody gets a prompt before there is something to work on. Cloned beside and then moved: half a clone is no clone.
  startup_script_behavior = "blocking"
  startup_script          = <<-EOT
    set -e
    if [ ! -e ~/udurgh ]; then
      rm -rf ~/udurgh.new
      # The pictures and models of old versions are left on GitHub until somebody asks for one.
      git clone --filter=blob:none --branch "$UDURGH_BRANCH" https://github.com/CassidyPrather/udurgh.git ~/udurgh.new
      git -C ~/udurgh.new switch -c "$CODER_WORKSPACE_NAME" || true
      mv ~/udurgh.new ~/udurgh
    fi
  EOT

  metadata {
    key          = "cpu"
    display_name = "Processor"
    script       = "coder stat cpu"
    interval     = 10
    timeout      = 1
    order        = 1
  }
  metadata {
    key          = "memory"
    display_name = "Memory"
    script       = "coder stat mem"
    interval     = 10
    timeout      = 1
    order        = 2
  }
  metadata {
    key          = "disk"
    display_name = "Its own disk"
    script       = "du -sh ~ | cut -f1"
    interval     = 1800
    timeout      = 120
    order        = 3
  }
  metadata {
    key          = "unpushed"
    display_name = "Not on GitHub"
    script       = "cd ~/udurgh && echo \"$(git log --oneline HEAD --not --remotes | wc -l) commits, $(git status --porcelain | wc -l) files\""
    interval     = 60
    timeout      = 20
    order        = 4
  }
}

# A shell opened in the browser is ended five minutes after its page is closed. What runs in tmux is not.
resource "coder_app" "claude" {
  agent_id     = coder_agent.main.id
  slug         = "claude"
  display_name = "Claude"
  icon         = "/icon/claude.svg"
  command      = "cd ~/udurgh && exec tmux -u new-session -A -s claude claude"
  open_in      = "tab"
  order        = 1
}

# https://registry.coder.com/modules/coder/code-server
module "editor" {
  count          = data.coder_parameter.editor.value == "true" ? data.coder_workspace.me.start_count : 0
  source         = "registry.coder.com/coder/code-server/coder"
  version        = "~> 1.6"
  agent_id       = coder_agent.main.id
  display_name   = "Editor"
  folder         = local.repo
  install_prefix = "${local.home}/.code-server"
  use_cached     = true
  open_in        = "tab"
  order          = 2
}

# What outlives a stop: the clone, the logins, Claude's conversations. It goes when the workspace is deleted.
resource "docker_volume" "home" {
  name = "coder-${data.coder_workspace.me.id}-home"

  # A new version of this file never empties it.
  lifecycle {
    ignore_changes = all
  }

  labels {
    label = "coder.workspace_id"
    value = data.coder_workspace.me.id
  }
  labels {
    label = "coder.workspace_name_at_creation"
    value = data.coder_workspace.me.name
  }
}

# Thrown away at every stop and made anew at every start.
resource "docker_container" "workspace" {
  count    = data.coder_workspace.me.start_count
  image    = docker_image.udurgh.image_id
  name     = "coder-${data.coder_workspace_owner.me.name}-${lower(data.coder_workspace.me.name)}"
  hostname = data.coder_workspace.me.name

  # In place of start.sh, which clones to /work. For a Coder that calls itself localhost, as its own example does.
  entrypoint = ["tini", "--", "sh", "-c", replace(coder_agent.main.init_script, "/localhost|127\\.0\\.0\\.1/", "host.docker.internal")]
  command    = []
  env        = ["CODER_AGENT_TOKEN=${coder_agent.main.token}"]
  host {
    host = "host.docker.internal"
    ip   = "host-gateway"
  }

  # Half of what other containers have when everybody wants the processor, limit or no limit.
  cpu_shares = 512
  cpus       = data.coder_parameter.cpu.value == "0" ? null : data.coder_parameter.cpu.value
  memory     = data.coder_parameter.memory.value * 1024

  security_opts = ["no-new-privileges:true"]
  capabilities {
    drop = ["ALL"]
  }
  destroy_grace_seconds = 20

  # Docker fills an empty volume with what the image has there, Claude Code among it.
  volumes {
    container_path = local.home
    volume_name    = docker_volume.home.name
  }

  labels {
    label = "coder.workspace_id"
    value = data.coder_workspace.me.id
  }
}
