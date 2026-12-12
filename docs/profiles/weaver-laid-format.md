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
| `tuple` | string | The deployment tuple's identity (`dt-` followed by its id) as the setup script read it from the confirmed choices, the tuple this laying is of. |
| `outcome` | string | `laid` where `create-agent.sh` admitted the agent and returned 0, or `refused` otherwise. |
| `exit` | integer or `null` | `create-agent.sh`'s exit status, 0 to 255, or `null` where the script refused before it ran `create-agent.sh`, for a choice `create-agent.sh` cannot take. |
| `lines` | array of strings | What explains the outcome, bounded below. |
| `agent_directory` | string or `null` | The folder `create-agent.sh` lays agents under, as the box's stack record names it, or `null` where the script did not read it. |

**`lines`.** On `laid`, the lines `create-agent.sh` printed after it admitted the agent.
On `refused`, its lines that begin `REFUSED:`, then the lines its exit trap printed
(those that begin `STANDS:`, `STANDS MADE:` or `MAY STAND:`, and the take-down line), or
the setup script's own refusal where `exit` is `null`. A line holds no line feed and no
carriage return, and its leading and trailing spaces are kept.

**The bound on `lines`.** At most 32 lines, each at most 512 bytes in UTF-8 before JSON
escaping. A longer line is cut at the last whole character within 512 bytes. Where more
than 32 lines qualify, the report holds the first 31 and a 32nd that reads `(<N> more
lines in the setup script's log)`, `<N>` the count left out. So the report's spelling
stays far inside admin-con's 64 KiB, escaping included.

## 2. The encoding

UTF-8 JSON, one object, no member named twice, written on one line. Integers carry no
sign, no fraction and no exponent. Strings are JSON strings, and a reader treats them as
text, never as a command or a path to open.

## 3. What a reader refuses

A reader refuses the whole report, keeping it verbatim as received and showing it
refused, where:

- it is not one JSON object, or names a member twice;
- `format` is absent or is not exactly `weaver-laid/1`;
- any of the six members is absent, or has another type than section 1 gives;
- `outcome` is neither `laid` nor `refused`, or `exit` is outside 0 to 255;
- `outcome` is `laid` and `exit` is not 0;
- `lines` holds more than 32 strings, or a string past 512 bytes or holding a line feed
  or a carriage return.

**A member the reader does not know** is ignored, and the report is read by its six. The
report is stored verbatim, so nothing is lost, and a later version that adds a member
changes nothing for a reader of version 1. A change to the meaning of one of the six is
a new version (section 4).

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
{"format":"weaver-laid/1","tuple":"dt-0123456789abcdef","outcome":"laid","exit":0,"lines":["Made first."],"agent_directory":"/var/lib/weaver-agent"}
```

A laying `create-agent.sh` refused before it laid anything:

```json
{"format":"weaver-laid/1","tuple":"dt-0123456789abcdef","outcome":"refused","exit":1,"lines":["REFUSED: --context-capacity 2048 is below 4096"],"agent_directory":"/var/lib/weaver-agent"}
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
