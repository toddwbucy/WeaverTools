# The appliance's laid report - format weaver-laid/1

**Status:** Draft, filed on 2026-12-12 on the branch `docs/weaver-laid-format`.
**Date filed:** 2026-12-12
**Document ID:** `weaver-laid-format`
**Parent:** `weaver-appliance-profile` (this directory), whose image carries the setup
script
**Class:** format document, per `deployment-profile-convention.md` section 3 in this
directory
**Authority:** the operator's ruling of 2026-11-25 that the setup script lives in the
WeaverAgent repository, and the operator's approval of 2026-12-12 that the setup script
lays the agent once Weaver Web's Confirm stands and reports to Weaver Web after.
**Editorial:** ASCII, absolute dates, prose at 88 characters.

---

## 0. What this document is

It states the format of the report that the appliance's setup script sends Weaver Web
once it has tried to lay the agent, `weaver-laid/1`. The setup script reads the
confirmed choices from Weaver Web, runs WeaverAgent's `create-agent.sh` with them, and
writes this report of the outcome. Weaver Web reads it through admin-con's `setup
report` at the stage `laid`, which carries one JSON object of at most 64 KiB and parses
nothing in it. The console stores the report verbatim, with its stage and the time it
arrived. The script owns the format, as the survey owns `weaver-survey/2`
(`weaver-survey-format.md` in this directory).

This document states the report's members, its encoding, what a reader refuses, how a
reader treats a member it does not know and a tuple other than the confirmed one, and
how a later version is told apart.

## 1. The members

The report is one JSON object with these six members, each required.

| Member | Type | Meaning |
| --- | --- | --- |
| `format` | string | Exactly `weaver-laid/1`. |
| `tuple` | string | The confirmed tuple's identity as the setup script read it from the confirmed choices, the tuple this laying is of: `dt-` and sixteen lowercase hex digits, as WeaverWeb's Spec section 6.2 names a tuple. |
| `outcome` | string | `laid`, `admitted` or `refused`, below. |
| `exit` | integer or `null` | `create-agent.sh`'s exit status, 0 to 255, a death by signal N written as 128 + N, as a shell writes it, or `null` where the setup script refused before it ran `create-agent.sh`. |
| `lines` | array of strings | What explains the outcome, below. |
| `agent_directory` | string or `null` | The folder `create-agent.sh` lays the agent's territory under, as an absolute path: the state drive's mount where `create-agent.sh` lays the agent there (the appliance profile, section 3.5), or `null` where the setup script refused before it named one. |

**`outcome`.** Three values, so an agent this run admitted never reads as refused.
**This run admitted the agent** where the agent's config root was absent before the
setup script ran `create-agent.sh` and stands as a folder after it exits. The config
root is `<base>/<name>`: `<name>` the agent's name, and `<base>` the folder the setup
script names to `create-agent.sh` in `WEAVER_ADMIN_CONFIG`, by default
`/etc/weaver/admin`. It is what `create-agent.sh`'s admission lays, by one rename. The
setup script tells admission that way alone, never by `create-agent.sh`'s words, so a
root an earlier run laid never counts as this run's. It holds one lock of its own,
exclusive, from the look before to the look after, so no other run of it lays the root
between the two looks. The lock covers the setup script's own runs alone. A
`create-agent.sh` run by another hand between the two looks, over the operator's SSH
door for one, is outside it, and a laying it makes there can be reported as this run's.

- `laid`: this run admitted the agent and `create-agent.sh` exited 0. The agent stands
  whole.
- `admitted`: this run admitted the agent and `create-agent.sh` exited other than 0, as
  where a step after the admission failed or a signal stopped it. The agent stands and
  needs no take-down. `lines` holds what the run wrote before it stopped, its words to
  finish by hand among them where it wrote any. A signal can stop the run before its
  exit trap runs, as SIGKILL always does, so its `lines` can name none of the steps
  still to finish.
- `refused`: this run admitted no agent, whatever `create-agent.sh`'s exit, 0 included,
  or the setup script refused before it ran `create-agent.sh`. Where the agent's root
  stood before the run, the report is `refused`, and `lines` holds what
  `create-agent.sh` said of it.

**`lines`.** The last lines that explain the outcome, at most 32:

- On `laid`, and on `refused` with an `exit` of 0, the last lines `create-agent.sh`
  wrote to its standard output.
- On `admitted` and on `refused` with an `exit` other than 0, the last lines it wrote to
  its standard error, its refusal, its exit trap's lines and any error a failed step
  printed among them, in the order written.
- On `refused` with `exit` `null`, the setup script's own refusal.
- Where nothing was written, `lines` is empty, and a reader shows that no reason was
  given.

**How the setup script writes a line.** It splits the output at each line feed and drops
empty lines. In each line it replaces every byte outside printable ASCII (0x20 to 0x7E)
with `?`, a tab, a carriage return and every byte that is not UTF-8 included. It cuts a
line past 512 bytes to its first 512. Where more than 32 lines qualify, it keeps the
last 31 and puts first a line that reads `(<N> earlier lines in the setup script's
log)`, `<N>` the count left out. So no output the setup script reads can make a report a
reader refuses, and the setup script keeps the whole output in its own log.

## 2. The encoding

- One JSON object (RFC 8259), UTF-8, with no byte-order mark. The whitespace RFC 8259
  allows may stand before the object and inside it. After the object stands nothing, or
  one newline, `\n`, and nothing else.
- The setup script writes the object on one line, `format` first, and one `\n` after it.
  A reader never depends on the order of members.
- At most 64 KiB for each report, 65,536 bytes, the newline counted. The bounds of
  section 1 hold a report under 36 KiB: 32 lines of 512 bytes, each at most doubled by
  escaping `"` and `\`, so 32 KiB, an `agent_directory` of at most 1024 bytes, at most
  2 KiB escaped, and the rest under 1 KiB.
- The bounds of sections 1 and 3 count a string's bytes as decoded, its value, never its
  escaped spelling in the JSON.
- Every string holds printable ASCII alone, 0x20 to 0x7E.

## 3. What a reader refuses

A reader refuses the whole report, and reads no member of it, for any of the following:

1. Bytes that are not UTF-8, that are not one JSON object, or that carry anything after
   the object except one `\n`.
2. More than 64 KiB.
3. A member name given twice. Parsers differ on which one wins, so a reader takes
   neither.
4. A `format` that is missing, or is not exactly `weaver-laid/1`.
5. A member of section 1 that is missing or of the wrong JSON type. `exit` and
   `agent_directory` may be `null`, and no other member may.
6. A `tuple` not matching `^dt-[0-9a-f]{16}$`.
7. An `outcome` other than `laid`, `admitted` or `refused`. An `exit` that is negative,
   written with a sign, fractional, written with an exponent, or above 255. `laid` with
   an `exit` other than 0, `admitted` with an `exit` of 0 or `null`. `refused` with any
   `exit` or `null` is read.
8. A `lines` of more than 32 strings, or a string in it of more than 512 bytes, as
   decoded, or outside printable ASCII.
9. An `agent_directory` that does not begin with `/`, is longer than 1024 bytes, as
   decoded, or is outside printable ASCII. An `agent_directory` of `null` with an
   `exit` other than `null`: the setup script names the folder before it runs
   `create-agent.sh`, so a `laid` or `admitted` report, and a `refused` report of a run,
   always names it.

**A member the reader does not know is kept and ignored.** It is not a cause to refuse.
A refused report stays stored verbatim, and nothing is read from it. A change to the
meaning of one of the six members is a new version (section 4).

**Two reports of one tuple.** A reader keeps every report, and "later" is the order the
reports arrive in at Weaver Web: the report carries no time and no run of its own. Once
a `laid` or `admitted` report of a tuple has arrived, it stands for that tuple's laying,
and a later `refused` report of the same tuple, such as a rerun's that found the agent's
root already standing, is shown beside it and never in its place. A later `laid` or
`admitted` report takes the place of an earlier one. A report records a laying, not that
the agent stands now: a take-down after it is told by admin's record, never by this
report.

**A tuple other than the confirmed one.** A reader compares `tuple` with the tuple the
setup's Confirm wrote. A report naming another tuple is kept as received and is not the
laying of the confirmed tuple: it neither satisfies a wait on the confirmed tuple's
laying nor stands for its outcome. Such a report can arrive where a rerun of the setup
script reports a laying it began before a newer Confirm. The reader shows it as of
another tuple.

## 4. How a later version is told apart

By `format` alone. A reader of version 1 refuses a report whose `format` is not
`weaver-laid/1` (section 3). A later version changes the string, and its document states
what it changes from this one.

## 5. Where the report is made, and what it does not do

The setup script makes the report after `create-agent.sh` returns, or after the script
refuses a choice `create-agent.sh` cannot take, and sends it with admin-con's `setup
report` at the stage `laid`. The report records the laying. It is not an order: Weaver
Web does nothing on the box because of it, and it carries no key, no credential and
nothing the setup script did not read or print.

## 6. Worked examples

A laying that stood:

```json
{"format":"weaver-laid/1","tuple":"dt-0123456789abcdef","outcome":"laid","exit":0,"lines":["Made first."],"agent_directory":"/mnt/weaver/state"}
```

A laying `create-agent.sh` refused before it admitted the agent:

```json
{"format":"weaver-laid/1","tuple":"dt-0123456789abcdef","outcome":"refused","exit":1,"lines":["REFUSED: --context-capacity 2048 is below 4096"],"agent_directory":"/mnt/weaver/state"}
```

An agent admitted whose last step failed:

```json
{"format":"weaver-laid/1","tuple":"dt-0123456789abcdef","outcome":"admitted","exit":1,"lines":["STANDS MADE: first was admitted before this run stopped, and needs no take-down."],"agent_directory":"/mnt/weaver/state"}
```

A laying the setup script refused itself, since the confirmed choices name no file type:

```json
{"format":"weaver-laid/1","tuple":"dt-0123456789abcdef","outcome":"refused","exit":null,"lines":["The confirmed tuple names no file type, so the agent cannot be laid from it. Make a new setup in Weaver Web."],"agent_directory":null}
```

The lines in these examples are illustrations. The real ones are whatever
`create-agent.sh` or the setup script printed.

## 7. Versions

Version 1 is the first.

## 8. Open

- The bound of 32 lines of 512 bytes is set from `create-agent.sh`'s refusal and
  exit-trap output as read on 2026-12-12, not from a measured worst case. A measurement
  may move it, as a new version.
