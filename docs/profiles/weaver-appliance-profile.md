# The agent appliance - deployment profile

**Status:** Merged in pull request 32 (2026-11-16) and revised with release 1.0 in pull
request 33 (2026-11-16); revised for release 2.0's base and the survey's format in pull
request 37 (merged 2026-11-17); revised for the appliance template, release 5.0, in the
`act/appliance-template` stack (pull request 44), not merged; revised for Fedora on the
branch `docs-appliance-profile-fedora`, not merged.
**Date filed:** 2026-11-15
**Document ID:** `weaver-appliance-profile`
**Class:** deployment profile, per `deployment-profile-convention.md` in this directory
**Authority:** the operator's written brief of 2026-11-14 on the appliance path, the
operator's rulings of 2026-11-14 and 2026-11-15, the rulings of 2026-11-16, the rulings
on the setup pages among them, the rulings of 2026-11-19 on the appliance template, the
choice of Fedora of 2026-11-21, the rulings of 2026-11-23 on the two environments, and
the rulings of 2026-11-29 and 2026-11-30 on the loop's Python. Where two of them differ,
the later one holds.
**Editorial:** ASCII, absolute dates, prose at 88 characters.

---

## 0. What this document is

The deployment profile of the agent appliance: a virtual machine, made from one sealed
image, that carries the WeaverAgent system for one agent.

This document decides nothing about any component and binds no Spec. A requirement on a
component is in that component's charter, and section 6 names the charter for each. A
sentence here is a ruling of the operator with its date, a requirement with its charter,
or a measurement with its record. Section 8 lists what is open.

**Five terms carry one meaning each in this document.**

- The **image** is the sealed disk image. One image exists for each version.
- An **appliance** is a virtual machine that an operator made from the image.
- The **console** is the Weaver Web server, the operator's management surface for many
  agents.
- The **agent** is the bounded thing: the processes of one WeaverAgent that run under
  their own UIDs.
- The **WeaverAgent system** is everything installed to run and to bound that agent:
  admin, the gate, the harness, the SPU, state management, and the two connectors.

This document never uses "the agent" for a component that holds a privilege. It names
the component.

## 1. The stance

The operator's ruling of 2026-11-15:

- We ship a tuple, and the operator produces their own.
- The image is disposable and carries what runs. The mounts carry what the agent keeps.
- Whatever the operator adds or changes after boot is the operator's to account for. No
  guarantee is offered about a changed box.
- Inbound is ours. Outbound is the operator's.
- The virtual machine and the service are built as simply as will work. Machinery for a
  later need is a later item.

Each section below applies it.

**The agent is bounded by the operating system under a UID.** The appliance does not
give the agent an operating system. It gives the WeaverAgent system a machine with
nothing else on it. The agent stays bounded inside that machine by its accounts and
permissions, as it is on any install. A privilege that an operator gives the agent
beyond what the WeaverAgent system needs is the operator's choice.

## 2. The substrate and the entry condition

**The substrate is a virtual machine on a hypervisor that the operator already runs.**
The entry condition is that GPU passthrough already works there. It is a condition. The
suite does not teach it.

**The first image is for KVM.** Proxmox is out of scope by the ruling of 2026-11-14, and
`toddwbucy/WeaverTools` issue 29 records one Proxmox condition to settle later. Other
hypervisor formats are later.

**The machine belongs to the operator and their hypervisor.** The operator makes the
virtual machine, attaches its disks, starts it and stops it. Weaver Web never touches a
hypervisor. It does not create, clone, start, stop, snapshot, network or destroy a
virtual machine. To start and stop the agent is to load and unload it through admin,
inside a running appliance.

**One flow serves a virtual machine and a host** (the operator's rulings of 2026-11-16
on the setup pages). **The console's shutdown stops the agent service and never the
machine, and the console may start it again, on a virtual machine and on a host alike**
(the operator's answers of 2026-11-16, recorded with the setup-pages rulings, items 14
and 18, in place of a shutdown command enabled on a virtual machine). Starting and
stopping the machine stay the operator's, in the hypervisor. Nothing is built for it as
of 2026-11-16.

**At the first boot the operator logs in at the console of the virtual machine, places
their SSH key, and sets the network by hand** (ruling of 2026-11-15). The operator logs
in as `weaver`, the image's starting account, whose password is expired at ship and
changed at that first login. `weaver` has sudo with no password, from one rule in
`/etc/sudoers.d` (the operator's approval of 2026-12-22). Root holds no key, its
password is locked, and it is not the login. SSH admits keys alone, and the image
carries no secret (ruling of 2026-11-16): the starting account's first password is a
shared default, expired at ship, so it opens nothing past the first login. That SSH
door is the operator's admin door, separate from Weaver Web, and the console never uses
it (the operator's rulings of 2026-11-16 on the setup pages). WeaverAgent's
`deploy/appliance/make/finish-copy` builds this first login. Release 1.0 disabled
cloud-init (ruling of 2026-11-16). Release 2.0 removes it outright. Cloud-init is not
part of this profile at this stage and is a later item, per section 8. systemd's own
first-boot paths stay as the base's systemd ships them and are named in the Spec of the
image build: what an operator feeds through them is the operator's to account for
(ruling of 2026-11-16). The first login is `weaver`'s on every image that `finish-copy`
seals. Phase 2 sets no root password, since root's is locked and the operator changes
`weaver`'s expired one at the first login. Phase 2 brings the operator's SSH key through
the console over TLS, per section 8.

**The shape of a deployment is the operator's choice.** The suite recommends a machine
given to one agent. It is a recommendation and no rule. In the operator's words: "we
just bring the board and the wires".

## 3. What the profile fixes

### 3.1 What the image carries

**The operating system is Fedora 45** (the operator's choice of 2026-11-21). The guest
operating system is the suite's and not the operator's: the operator downloads an
appliance, a Fedora virtual machine with the binaries already installed (the operator's
rulings of 2026-11-23). Under the operator's decision 4 of 2026-11-15, an operating
system change with a recompile moves the release. No release number is assigned to the
Fedora image in this repository.

**The record of the earlier releases.** Release 1.0 was built on Ubuntu 26.04 and
carried Ubuntu's prebuilt and signed module of the 615 branch, which loaded under Secure
Boot. Releases 2.0 to 5.0 were built on Arch Linux, pinned (the operator's ruling of
2026-11-16): the arch-boxes cloud image of 2026-11-15, its packages brought to the Arch
Linux Archive's snapshot of that day and never past it, with Arch's own prebuilt open
kernel module of the NVIDIA driver, release 620.70.06, and the kernel held to match it.
No compiler ran near the driver. Arch signs no module with a key that a firmware trusts,
so Secure Boot stayed off on those releases.

**Three facts of the Fedora image are unmeasured:** the NVIDIA driver's release, the
driver's package source, and the kernel on the appliance. So is whether the driver's
module loads under Secure Boot.

**The loop's interpreter is Python 3.15 from Fedora's default repositories, one Python
for each agent** (the operator's rulings of 2026-11-29 and 2026-11-30). The loop runner
uses the standard library alone (the ruling of 2026-11-30). The runner needs Python 3.12
or later, and refuses an older interpreter at a load (WeaverAgent's
`weaver-harness-Spec` section 2.5 and `weaver-harness-loop-contract` section 7). Python
3.15.2 was measured on the first agent appliance on 2026-11-26 (WeaverAgent's
`docs/project/brief-2026-11-26-the-loop-process.md` at commit
`ff9ee580688327e0417eb40494fad0d4fb40caaf`).

**The binaries of the WeaverAgent system are compiled from named commits.** Releases 1.0
to 5.0 compiled them inside the image, then removed the build tooling and the source
trees and sealed the image. The image states the commits it was compiled from, its
driver version and its own version.

**How a Fedora image is made.** In development the stack is built on a build virtual
machine and carried, as one set of bytes, to a clean Fedora virtual machine by the carry
set (the carry act's brief, WeaverAgent's `docs/project/brief-2026-11-23-carry.md` at
commit `ff9ee580688327e0417eb40494fad0d4fb40caaf`). That virtual machine is then
finished and sealed. The written build of the Fedora image is not in this repository yet.

**The build is made to be reproducible from its commits** (ruling of 2026-11-15). Two
build settings do it: a compiler flag that fixes the names of the compiler's temporary
files, and a list of card architectures that carries compiled kernels only and no
intermediate code. The list is sm_86, sm_89, sm_120a and sm_121a, in the toolchain's own
names.

**The cost is a condition of this profile: a card whose architecture is not on the list
does not run this image.**

**The image carries no model and no state.** Both live on disks that the operator
attaches.

**The image carries no shared key and no shared secret.** Each box makes its two
connectors' keys at its own first boot (the ready layer, below).

**The image carries the survey and the ready layer, from release 5.0** (the operator's
rulings of 2026-11-19). On that day the operator walked a virtual machine made from
release 4.0 through the console's setup pages by hand, and ruled the work into two
phases. Phase 1 is the template alone: a virtual machine made from the image holds
everything it needs to operate as a Weaver agent appliance, with nothing typed. Phase 2
is what an operator does with the template: pairing it, the drives, the reports and the
agent. The survey runs locally, and its report crosses over TLS. The report's form is
`weaver-survey/1`, stated in `weaver-survey-format.md` in this directory. The ready
layer is the connectors' two accounts and the pairing account, the folders the pairing
uses, and a unit that makes each connector's key and request at a box's first boot,
before any login. The Spec of the retired Arch image's build states both
(`docs/profiles/weaver-appliance-build-Spec.md` section 2, in this repository's git at
`7661e66c41730538d63eb3aa54aade8863528c22`). The survey stands in `appliance/survey/`.
Releases 1.0 to 4.0 carry neither.

**The image will carry a setup script** (the operator's rulings of 2026-11-16 on the
setup pages and the operator's addendum of the same day). The appliance's console goes
straight to the setup script, which pairs the appliance with the console, runs the
survey, and lays its disks, per section 3.5. It is phase 2's, and section 8 names it.
Once Weaver Web's Confirm stands, it lays the agent with WeaverAgent's `create-agent.sh`
(the operator's approval of 2026-12-12) and shows the outcome at the appliance's console,
per section 3.5. It sends Weaver Web no report of it: `setup report` takes the survey's
alone (`weaver-web-Spec` section 8.3).

**The image does not update itself.** Automatic package updates and firmware updates are
off. What the operator changes after boot is the operator's, per section 1.

**The seal ends with a compaction, and the published digest is the digest of the
compacted file.**

### 3.2 Inbound

**The image's own boot rules drop inbound traffic and accept SSH** (ruling of
2026-11-15). The image ships with SSH off, and the operator may turn it on (the
operator's ruling of 2026-11-27). Then the appliance listens on SSH alone, and SSH
admits keys alone. The setup and the console use no listener but SSH (the operator's
addendum of 2026-11-16 to the setup-pages rulings, item 9). A port that a declaration
names is the agent's own surface, and declared ports are later work (the operator's
design-first ruling of 2026-11-16).

**Admin owns one named table for each agent and never the whole firewall** (rulings of
2026-11-14 and 2026-11-15). A
declaration that names a tool or exposes the gate names its ports. Every load replaces
admin's table before it opens anything, and the table is not persisted (ruling of
2026-11-15). Ports that a declaration opens belong to the operator's arrangement.
Admin's table is the mechanism and not the authority.

**One property of the mechanism is stated here because it binds two documents.** In
nftables an accept in one table does not override a drop in another table. So an accept
in admin's table does not by itself open a port through the image's boot rules. As of
2026-11-15 no declaration can name a port, and nothing is built for it. Section 8
carries the open cell.

### 3.3 Outbound

**The image carries no egress limit** (ruling of 2026-11-14, confirmed 2026-11-15). What
an appliance reaches is the operator's declaration and the operator's network.

**The time source is the operating system's default, a server the operator can set.**
Any accurate source serves.

### 3.4 Storage

**Two mount points are the defaults, `/mnt/weaver/models` and `/mnt/weaver/state`, and
the operator may choose another for either at setup (`weaver-survey-format`, version
2).** The models mount is plural by the operator's rulings of 2026-11-16 on the setup
pages, which supersede the singular of 2026-11-14. The operator attaches the disks in
the hypervisor. At the appliance's console the operator chooses a disk or a folder for
each and confirms it. The appliance formats and mounts a whole disk, and bind-mounts a
folder, so each place is a mount either way, and it never formats the appliance's own
disk, per section 3.5 (the same rulings, and the operator's word of 2026-12-12 that the
layout is the operator's choice). The image lays both as empty directories. Sizes are
stated in GiB, the one unit across the setup flow (the same rulings).

**A load requires the models place and the state place to be mounts, and a bind mount is
one.** Both are required for every agent: the state place "because the system prompt
lives in state and the unload's automatic save point lands there" (the operator's
rulings of 2026-11-16 on the setup pages, which supersede the ruling of 2026-11-15 that
the state mount is required only where the declaration elects state). **The only hard
floor is room for the model** (the operator's word of 2026-12-12, 01:58 UTC). So a state
place under 10 GiB draws a warning at setup that the operator may pass, and no refusal
at load: the 10 GiB of 2026-11-16 is a recommendation. On a smaller place the agent
loads and runs the same, and what it keeps has less room: a save point is written only
where room for it stands free. WeaverAgent's `weaver-admin-PRD` section 4.1 still states
the load's check as a separate filesystem, and its load makes neither check yet
(measured 2026-12-12).

**Where agents are laid is the folder the box's stack record names as its
`agent-directory`.** The install names `/var/lib/weaver-agent`, on the image's root, and
the image is disposable, so the setup script's default puts what the agent keeps on the
mounts. **For January, phase 2 lays the agent's folder on the state drive by default**
(the operator's picks of 2026-12-12, and the operator's word of the same day that
January keeps this layout): the folder holds the agent's territory and its home side by
side, as `create-agent.sh` lays them today. The setup script writes the state drive's
mount as the record's `agent-directory`, where `create-agent.sh` lays the folder, and
formats the state drive as ext4 with project quotas and mounts it `prjquota`, so
`create-agent.sh`'s `--home-quota` caps the home at a fixed default. **This layout is
the default the setup script offers, not a requirement** (the operator's word of
2026-12-12): the operator may choose another, one disk for both uses or the appliance's
own disk among them, and the setup script refuses none but for room for the model. The
setup script passes `--home-quota` only where the place chosen is ext4 mounted
`prjquota`, which `create-agent.sh` requires of it, and leaves it out elsewhere, so the
home is not capped there and the laying goes on. What the agent keeps, its save points
among it, lies where the operator puts the agent's folder: a layout on the appliance's
own disk loses it when the image is replaced. **After January the home moves to the
appliance's own disk**, at `/home/weaver-<name>`, and the state drive keeps
`/var/lib/weaver/<name>/trace/` and `/var/lib/weaver/<name>/state/` (the operator's
ruling of 2026-11-26, which the operator put after January on 2026-12-12: "yes we can do
that after January"). That is its own act. Sections 3.5 and 8 follow.

**The automatic save point that the unload writes is in scope, on the state disk** (the
operator's rulings of 2026-11-16 on the setup pages). It is the existing save point
path, in the agent's folder, and no new persistent store. In releases 1.0 to 5.0 the
agent's folder is in its territory on the image's root (above), so a save point written
there outlives a restart of the virtual machine but not the image's replacement. It is
on the state disk once phase 2 lays the agent in the default layout, with the folder
inside it, on the state drive. In a layout the operator chooses, it lies with the
agent's folder (above). The first agent "declares a store and keeps the system prompt"
(ruling of 2026-11-16) and keeps that save point. Its test puts a prompt into state,
loads, unloads, shuts the virtual machine down, restarts, reloads, and finds the prompt
restored. Save points that the operator manages stay out of scope. Section 8 names them
as a later item.

### 3.5 The agent service

**Nothing in the image starts the agent.** From phase 2, per section 8, the connectors
come up after a boot and the console sees the appliance. Release 5.0 installs no
connector unit, so it starts no connector. The agent stays unloaded until the console
asks admin to load it. An operator's own packaging is the operator's business.

**Connector keys and certificates live on the image's root disk.** Each box makes its
two keys at its first boot, before any login (section 3.1). So a new image is a new
enrollment. The operator does it with the pairing code of the paragraph below (the
operator's rulings of 2026-11-16 on the setup pages).

**An upgrade moves the state and the model to a machine made from the new version.** The
mounts carry them, and only what lies on them: a layout that puts the agent's folder on
the appliance's own disk leaves it behind (section 3.4). The agent's config root and its
two accounts are on the image's root in every layout (section 8), so a new image does
not carry them. **A new image never takes up the old agent as itself**: it makes a new
agent, which brings the old agent's state in, and that state is the new agent's
provenance (the operator's rulings of 2026-11-24 and 2026-12-11). `create-agent.sh`'s
refusal to lay a folder where one already stands is consistent with that. Section 5
states what is claimed about the result.

**The appliance pairs with the console by a code that the appliance shows** (the
operator's rulings of 2026-11-16 on the setup pages, and his addendum of the same day,
items 7 and 9, in place of the pairing line of 2026-11-14). The flow, as recorded
beneath the addendum:

1. The operator logs in at the appliance's console as `weaver`, changes the expired
   password, and starts the setup script, which runs through sudo (the operator's ruling
   of 2026-11-25) and asks for the console's address and port. The console does not go
   to the script in place of a login.
2. The appliance dials the console over TLS and shows a short one-time code and the
   console's fingerprint.
3. In the console the operator compares the fingerprint and enters the code. The
   connectors send the public halves of keys made in the box, the console signs them,
   and mutual TLS comes up. The survey runs locally, and its report crosses over TLS.
4. The operator picks the model in the console, which starts its download.
5. The console shows a command to run at the appliance's console. It starts the drive
   setup: the state place, with a warning the operator may pass under 10 GiB, and the
   models place, with room for the model, the only hard floor. Each is a disk or a
   folder, shown and confirmed before a disk is formatted and mounted or a folder
   bind-mounted (section 3.4).
6. The appliance pulls the model over TLS from the console's cache and checks its
   digests.

**Once the console's Confirm stands, the setup script lays the agent** (the operator's
approval of 2026-12-12). It reads the confirmed choices from the console, runs
WeaverAgent's `create-agent.sh` with them, and shows the outcome at the appliance's
console. No document states a form for that outcome, since none is sent: `setup report`
takes the survey's report alone (`weaver-web-Spec` section 8.3). `create-agent.sh` makes
the agent's own accounts. It lays the agent's folder under the folder the box's stack
record names, which in phase 2 is the state drive's mount by default (section 3.4).

The pairing step belongs to the connectors. The setup script and its drive setup are the
image's, phase 2's, per section 8. In the rulings: "Every root act runs on the box at a
screen the operator is sitting at, so admin's grant does not grow." From phase 2, per
section 8, the connectors dial the console on every boot and redial a dropped link, and
load and unload do not drop them (the addendum, item 9). From pairing onward the
console's whole reach is its connectors. The appliance dials the console. The console
does not dial the appliance.

**SSH is the operator's admin door, separate from Weaver Web, and setup never uses it**
(the operator's rulings of 2026-11-16 on the setup pages, and the addendum's items 4 and
9). It is the door of section 2.

## 4. What the declaration still chooses

The profile fixes the machine's software. The operator still chooses the following for
each agent, and each choice is part of that agent's arrangement.

| Choice | Where it is made | Note |
|---|---|---|
| The model | the declaration | The bytes live on the models mount. |
| Whether the agent elects a store (the engine) | the declaration | It stays a choice for each agent. The state mount is required for every agent either way (the operator's rulings of 2026-11-16 on the setup pages). Under 10 GiB it draws a warning at setup the operator may pass, and no refusal at load (the operator's word of 2026-12-12, section 3.4). The first agent declares a store and keeps the system prompt (ruling of 2026-11-16). |
| Where the trace goes | a field on Weaver Web's declaration page, set when the agent is created | The suite sends the trace where it is told. A file, `/dev/null` or anything else: what stands behind it is the operator's. |
| The ports of a tool or of the gate | the declaration | Later work: none in releases 1.0 to 5.0, per section 3.2 (the operator's design-first ruling of 2026-11-16). |
| The card, and the virtual CPU model | the hypervisor | Both are members of the tuple, per section 5. |
| What the appliance may reach | the operator's network | The image places no limit. |

## 5. How a deployment is recorded on the tuple

**The image version is a member of the deployment tuple.** A version is written
`<release>.<respin>`. The release moves when the binaries move. The respin moves when
only the operating system layer moves. A respin never recompiles. If the binaries change
for any reason, the release moves.

**Each image version has one annotated tag, named `appliance/<version>`,** in
`toddwbucy/WeaverAgent`, on the commit that the version was compiled from. The tag
message carries the version, the digest of the image's install record and the test
count. The operator pushes the tag. The record is keyed by version and not by commit.

**The driver version, the card and the guest CPU are members of the tuple.** The guest
CPU joined on 2026-11-15: the math library selects code paths from CPU features.

**The run card records the tuple as shipped.** It also records the ports that a
declaration opened and the trace sink that the operator chose. No guarantee is offered
about the tuple as running. An operator who changes the box has produced their own
tuple.

**The image carries a manifest of its files and links.** It stays available as a tool
that the operator may run. Nothing runs it automatically.

**Reproducibility is claimed within one version on one hardware set.**

## 6. The asks of the charters

Each row is a requirement that this profile needs from a component. The requirement
lives in the charter named. This document does not state it with authority.

| Charter | What the profile needs | Where it stands on 2026-11-15 |
|---|---|---|
| `weaver-admin-PRD` (WeaverAgent) | The mount tests of section 3.4, made at every load: each place a mount, a bind mount being one, and no refusal by size (the operator's word of 2026-12-12). One named table, replaced at every load and not persisted. No autostart. | Sections 7.1 to 7.5, on pull request 561, under amendment for the rulings of 2026-11-15. On 2026-12-12 its sections 4.1 and 7.5, and `weaver-admin-Spec-vm-environment` section 1, still state a separate filesystem, and an act in WeaverAgent moves them. |
| `weaver-agent-PRD` (WeaverAgent) | One clarifying sentence: the rule that no listening socket exists binds the program's own processes. | Owed in the act that adds the port member to the declaration. |
| `weaver-admin-operator-contract` (WeaverAgent) | The member that carries the operator's choice of trace sink from the console to admin. | Not filed. |
| the deployment tuple (WeaverAgent) | The guest CPU as a member. The tag of section 5. | Not filed. |
| `weaver-web-PRD` (WeaverWeb) | Enrollment on the link port, with keys made in the appliance and signed by the console. The link's one unauthenticated surface, with the two browser pages that answer before a session named apart. The console described as management-plane software. The trace sink as a declared field. The clone of an enrolled appliance as a note. The model source ruled on 2026-11-16: Hugging Face only, for now. | On pull request 118, under amendment for the rulings of 2026-11-15. |
| this repository | The Spec of the image build, under this profile. | The Arch image's stands in git at `7661e66c41730538d63eb3aa54aade8863528c22`. The Fedora image's is not written. |

**The image build's Spec is the one artifact gated on issue 28.** The enrollment work
and the admin work are not gated on it.

**On models.** Models come from Hugging Face only, for now, and a local source is later
work (the operator's rulings of 2026-11-16 on the setup pages, section 2, superseding
the four sources of 2026-11-14). The console pins each pull by commit and every file's
digest, keeps the access token in its own store and the pulled model in its own cache,
and the appliance pulls the model from that cache over TLS (the same rulings). They
place no limit on what an appliance reaches, since the claim that an appliance never
reaches the internet was withdrawn on 2026-11-15.

## 7. The evidence, and what is owed

### 7.1 What is measured

**Two determinism counts exist.** Each is a count with its tuple. Neither is a rate.

| Member | One card, 2026-11-12 | Two cards, 2026-11-13 |
|---|---|---|
| Count | 464 of 464 turn slots identical | 86 of 86 turns identical |
| Model and precision | qwen2.5-0.5b-instruct at q6_k | Granite 4.2 30B at bf16, with one LoRA adapter |
| Cards | one NVIDIA RTX A6000, passed through whole | two NVIDIA RTX A6000, passed through whole |
| Binaries | compiled on the host, carried unchanged into the guest | the same |
| Driver | 620.70.06 on host and guest | the same |
| Host | CachyOS, kernel 7.3.3-1-cachyos | the same |
| Guest | Ubuntu 26.04.1, kernel 7.0.0-38-generic | the same |

The one-card count is recorded at
`experiments/vm-per-agent/template-clone/results/2026-11-12-determinism-slice.md`. The
result note of the two-card count is not in a repository. It is owed here.

**Those counts rest on less than every byte held by hash.** The binaries and the engine
libraries were the same files by digest. The CUDA runtime was a separate install on each
side. The kernel modules were separate builds of one driver version. The C library, the
math library and the C++ runtime were each distribution's own. Nothing was
pre-registered. The host was not run again after the guest.

**They do not cover the image.** As recorded for the earlier releases: those images
compiled their binaries in place; release 2.0 carried driver 620.70.06, the release the
counts ran, as Arch's prebuilt open module, on Arch Linux; release 1.0 carried the 615
branch on Ubuntu. A run of such a sealed image against that host varies the build site,
the operating system and its libraries, and the driver's build at once. No count covers
the Fedora image. Its driver is unmeasured (section 3.1).

**The build site is a participant.** A measurement on 2026-11-14 compared repeated
builds from the same commits. Two shipped files differed between builds: the SPU and the
CUDA engine library, the two files that the CUDA compiler produces. The compiled kernels
were identical in every build. With the two settings of section 3.1, every shipped file
was byte-identical across builds. This is the first measurement in the program that
shows the build site to be a participant, and it bears on issue 28. Its result note is
not in a repository. It is owed with the act that adopts the two settings.

**A sealed image was built and proved on 2026-11-15, as the fifth build.** The proof
found SSH as the only listener, every file and link of the manifest in place, no
first-boot seed, no secret, and the held kernel. That image predates the rulings of
2026-11-15. It is a proof artifact and is not version 1. The proof's result note is not
in a repository. It is owed with the Spec of the image build.

**Release 2.0's evidence stands in the Spec of the image build**
(`docs/profiles/weaver-appliance-build-Spec.md`, in git at
`7661e66c41730538d63eb3aa54aade8863528c22`), which records its record build and the
cardless proof of the sealed image.

### 7.2 What is owed

**`toddwbucy/WeaverTools` issue 28 holds the cells.** Binaries built on each side are
run on each side. The driver branch is varied alone. The sealed image is run against the
host. A respin is run against its parent. Every library is hashed from the running
process on both sides. One cell was added on 2026-11-15: the same image, the same card,
a different virtual CPU model, the same probe set.

**A power cap arm is owed** (ruled in full on 2026-11-15). One card at a time, never
two. The widest lever that the card allows. The order low, then high, then low. The
prediction is written before the run. The result goes into this repository. What exists
is the clock-state result: 2,616 of 2,616 turns reproduced on 2026-09-07 with the
graphics clock locked from 210 to 1890 MHz.

**The order is issue 28's cells, then the cap arm.**

**The template's reliability, proposed for the operator's ruling.** The rulings of
2026-11-19 ask that phase 1 be made reliable before phase 2 begins. The bar proposed in
the `act/appliance-template` stack: three runs of `make-template.sh` from clean, one
after another and unattended, each sealing and passing the proof with its ready row and
its second boot. Every shipped binary is byte-equal across the three. The requests
differ, as keys made at three first boots must. The stamps and the manifests differ only
where each difference is explained. A run counts only if no code changed after it. The
operator rules on the bar, and its result is recorded in the Spec of the image build.

### 7.3 Falsifier

Any difference in the emitted token ids, or in the entropy of any token, on any turn of
the probe set falsifies the claim for the cell that showed it. A failed cell names what
still has to be captured into the binary or held by the image.

## 8. Later items, and what is open

**Later, and named as later.**

- First-boot settings through cloud-init.
- Proxmox, and other hypervisor formats.
- Card architectures beyond the list of section 3.1.
- Any claim across image versions. None is made until a rig exists to test one.
- Save points that the operator manages on an appliance. When they come, they live with
  the agent's folder, on the state disk by default (rulings of 2026-11-16, section 3.4).
- The appliance's setup script, with its drive setup (the operator's rulings of
  2026-11-16 on the setup pages and his addendum of the same day). The operator logs in
  at the console as `weaver`, changes the expired password, and starts it, and it runs
  through sudo (the operator's ruling of 2026-11-25). The console does not go to it in
  place of a login. Phase 2 (the rulings of 2026-11-19).
- The operator's SSH public key reaching the appliance through the console over TLS
  after pairing. SSH takes that key and never a password (the addendum of 2026-11-16).
  The setup script's drive-setup run fetches the key over the paired link and writes it,
  since writing it is a root act and the connectors hold no root, and running the setup
  command again writes a changed key. Phase 2.
- The survey's two runs by the setup script, at the stages `pairing` and `drives`, each
  report crossing over TLS (the operator's rulings of 2026-11-16 on the setup pages).
  The image carries the survey from release 5.0 (section 3.1). Phase 2.
- The connectors' box facts that WeaverWeb's Spec (section 8.2) gives to the image's
  install: `gate_socket` for gate-con, and `trace_socket`, `weaver_admin` and
  `admin_log` for admin-con. Each is required with no default, so no connector's service
  starts without them. Phase 2.
- The accounts of a one-agent appliance, six: `weaver`, `weaver-admin`,
  `weaver-admincon`, `weaver-gatecon`, `weaver-<name>` and `weaver-<name>-state` (the
  operator's ruling of 2026-11-26, which supersedes the fixed account `weaver-agent` of
  the answers of 2026-11-16, items 17 and 19). `create-agent.sh` makes the agent's two,
  `weaver-<name>` and `weaver-<name>-state`, when the setup script lays the agent
  (section 3.5). Phase 2, with the agent's creation. The two connectors' accounts are in
  the image from release 5.0 (section 3.1).
- For January, by default, the agent's folder on the state drive, its home and its
  territory (declaration, logs, trace, save points) side by side: the stack record names
  the state drive's mount, and the home is capped by a project quota (section 3.4, the
  operator's picks of 2026-12-12). The root disk keeps the agent's config root,
  `/etc/weaver/admin/<name>`, and its two accounts, and nothing else of it. After
  January, the home on the appliance's own disk at `/home/weaver-<name>` (the operator's
  ruling of 2026-11-26, put after January on 2026-12-12). Phase 2.
- The console's shutdown as a stop of the agent service alone, which the console may
  start again, on a virtual machine and on a host alike (the same, items 14 and 18).

**Open, each with who settles it.**

- **The run card's definition.** The run card is the operator's term for a JSON file.
  The rulings of 2026-11-15 record three things on it. The paper that defines it is not
  in a repository as of 2026-11-15. Settled when the operator places it.
- **Whether `toddwbucy/WeaverWeb` also carries the tag of section 5.** The image
  compiles the two connectors from a WeaverWeb commit. Settled by the operator.
- **Where the image is published.** Settled by the operator.
- **How admin's table opens a declared port through the image's boot rules.** Settled
  in the act that adds the port member to the declaration, by the Spec of admin and the
  Spec of the image build together.
- **The respin path.** A respin never recompiles, so it must carry a release's binaries
  into a new operating system layer. No such path is built. Until one is, a security fix
  is a new release. Settled by the Spec of the image build.
