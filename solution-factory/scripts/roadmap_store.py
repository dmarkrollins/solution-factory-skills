#!/usr/bin/env python3
"""
Manage roadmaps: .solution-factory/roadmaps/ROADMAP-NNN/.

A roadmap chases one objective through outcome milestones that group ideas
(and, where needed, epics).

  roadmap.json  references and dated confirmations; written only by this script
  roadmap.md    hand-written prose, plus one generated block between markers

Progress is never stored. It is looked up from idea.md and sequence.json each
time, so nothing has to report back to a roadmap. No markdown is ever parsed.
"""

import argparse
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import idea_store  # noqa: E402
from generate_sequence import load_sequence  # noqa: E402

START_MARK = "<!-- roadmap:generated:start -->"
END_MARK = "<!-- roadmap:generated:end -->"
_MARK_PREFIX = "<!-- roadmap:generated"

_ROADMAP_ID_RE = re.compile(r"^ROADMAP-(\d+)$")
_IDEA_RE = re.compile(r"^idea-(\d+)$", re.IGNORECASE)
_EPIC_RE = re.compile(r"^epic-(\d+)$", re.IGNORECASE)

# Item states that mean the roadmap itself needs attention.
FLAGGED = ("discarded", "missing", "deferred", "empty")


def _cmd(text):
    """A slash command as the user has to type it (prefixed in the published plugin)."""
    plugin = Path(__file__).resolve().parent.parent / ".claude-plugin" / "plugin.json"
    return ("/solution-factory:" if plugin.exists() else "/") + text


def _now():
    return datetime.utcnow().isoformat() + "Z"


def _roadmaps_dir(root="."):
    return Path(root) / ".solution-factory" / "roadmaps"


def _json_path(roadmap_id, root="."):
    return _roadmaps_dir(root) / roadmap_id / "roadmap.json"


def _md_path(roadmap_id, root="."):
    return _roadmaps_dir(root) / roadmap_id / "roadmap.md"


def normalize_ref(ref):
    """Canonical form of an idea or epic ID; None for anything else."""
    text = str(ref).strip()
    m = _IDEA_RE.match(text)
    if m:
        return f"IDEA-{int(m.group(1)):03d}"
    m = _EPIC_RE.match(text)
    if m:
        return f"epic-{int(m.group(1)):02d}"
    return None


# ---------------------------------------------------------------------------
# Looking things up
# ---------------------------------------------------------------------------


class _Project:
    """Read-only view of the ideas and epics in one project."""

    def __init__(self, root="."):
        self.root = root
        data, _ = load_sequence(root)
        self.epics = {}
        for epic in (data or {}).get("epics", []):
            self.epics[normalize_ref(epic["id"]) or epic["id"]] = epic

    def epic_title(self, epic_id):
        path = Path(self.root) / ".solution-factory" / "epics" / epic_id / f"{epic_id}.json"
        try:
            return json.loads(path.read_text()).get("title", "") or ""
        except (OSError, ValueError, AttributeError):
            return ""

    def epic(self, epic_id):
        """Progress of one epic, computed from its stories (never epic.status)."""
        info = {"ref": epic_id, "kind": "epic", "title": "", "done_stories": 0,
                "total_stories": 0, "deferred_stories": 0}
        epic = self.epics.get(epic_id)
        if epic is None:
            return dict(info, state="missing")

        statuses = [s.get("status") for s in epic.get("stories", [])]
        done = statuses.count("done")
        deferred = statuses.count("deferred")
        open_count = len(statuses) - done - deferred
        if not statuses:
            state = "empty"
        elif "active" in statuses:
            state = "active"
        elif open_count:
            state = "in_progress" if done else "not_started"
        else:
            state = "done" if done else "deferred"
        return dict(info, title=self.epic_title(epic_id), state=state, done_stories=done,
                    total_stories=len(statuses), deferred_stories=deferred)

    def idea_epics(self, frontmatter):
        raw = frontmatter.get("epic_num", "")
        return [normalize_ref(p) or p.strip() for p in raw.split(",") if p.strip()]

    def idea(self, idea_id):
        info = {"ref": idea_id, "kind": "idea", "title": "", "idea_state": None,
                "epics": [], "done_stories": 0, "total_stories": 0, "deferred_stories": 0}
        found = idea_store.show(idea_id, self.root)
        if "error" in found:
            return dict(info, state="missing")

        fm = found["frontmatter"]
        info.update(title=fm.get("title", ""), idea_state=fm.get("state", ""))
        if info["idea_state"] == "discarded":
            return dict(info, state="discarded")
        if info["idea_state"] != "promoted":
            return dict(info, state="not_started")

        epics = [self.epic(e) for e in self.idea_epics(fm)]
        info["epics"] = epics
        for key in ("done_stories", "total_stories", "deferred_stories"):
            info[key] = sum(e[key] for e in epics)
        states = [e["state"] for e in epics]
        if not states or "missing" in states:
            state = "missing"
        elif all(s == "done" for s in states):
            state = "done"
        elif "active" in states:
            state = "active"
        elif "in_progress" in states or ("done" in states and "not_started" in states):
            state = "in_progress"
        elif "not_started" in states:
            state = "not_started"
        else:
            state = "empty" if "empty" in states else "deferred"
        return dict(info, state=state)

    def item(self, ref):
        return self.idea(ref) if ref.startswith("IDEA-") else self.epic(ref)

    def covered_epics(self, ref):
        """Epic IDs a roadmap reference stands for."""
        if ref.startswith("epic-"):
            return [ref]
        found = idea_store.show(ref, self.root)
        if "error" in found:
            return []
        return self.idea_epics(found["frontmatter"])


def _item_command(item):
    """The command that moves an unfinished item forward."""
    if item["state"] in FLAGGED:
        return _cmd("roadmap revise")
    if item["kind"] == "idea":
        if item["idea_state"] == "planned":
            return _cmd(f'create-stories --from-idea="{item["ref"]}"')
        if item["idea_state"] != "promoted":
            return _cmd(f"ideas plan {item['ref']}")
        open_epics = [e for e in item["epics"] if e["state"] in ("active", "in_progress", "not_started")]
        open_epics.sort(key=lambda e: e["state"] != "active")
        if not open_epics:
            return _cmd("roadmap revise")
        item = open_epics[0]
    if item["state"] == "active":
        return _cmd("solution resume")
    return _cmd(f"solution epic {item['ref']}")


# ---------------------------------------------------------------------------
# Evaluating a roadmap
# ---------------------------------------------------------------------------


def _evaluate_milestone(milestone, project):
    items = [project.item(ref) for ref in milestone["items"]]
    work_done = bool(items) and all(i["state"] == "done" for i in items)
    flagged = [i["ref"] for i in items if i["state"] in FLAGGED]
    if milestone.get("confirmed"):
        status = "confirmed" if work_done else "reopened"
    elif work_done:
        status = "awaiting confirmation"
    elif flagged or not items:
        status = "needs revision"
    elif any(i["state"] in ("active", "in_progress", "done") for i in items):
        status = "in progress"
    else:
        status = "not started"
    return {
        "id": milestone["id"], "title": milestone["title"], "goal": milestone["goal"],
        "confirmed": milestone.get("confirmed"), "status": status, "work_done": work_done,
        "flagged": flagged, "items": items,
        "done_items": sum(1 for i in items if i["state"] == "done"),
    }


def _next_step(roadmap, milestones):
    for m in milestones:
        if m["confirmed"]:
            continue
        if m["work_done"]:
            return {"milestone": m["id"], "item": None, "command": _cmd("roadmap"),
                    "why": f"all work is done; confirm the goal: {m['goal']}"}
        open_items = [i for i in m["items"] if i["state"] != "done" and i["state"] not in FLAGGED]
        if not open_items:
            return {"milestone": m["id"], "item": None, "command": _cmd("roadmap revise"),
                    "why": "this milestone has nothing that can be worked on"}
        rank = {"active": 0, "in_progress": 1}
        item = sorted(open_items, key=lambda i: rank.get(i["state"], 2))[0]
        return {"milestone": m["id"], "item": item["ref"], "command": _item_command(item),
                "why": f"{item['ref']} {item['title']}".strip()}
    if not roadmap["objective"].get("confirmed"):
        return {"milestone": None, "item": None, "command": _cmd("roadmap"),
                "why": "every milestone is confirmed; confirm the objective"}
    return {"milestone": None, "item": None, "command": _cmd(f"roadmap close {roadmap['id']}"),
            "why": "the objective is confirmed"}


def _pending(roadmap, milestones):
    if roadmap["state"] != "active":
        return []
    pending = [
        {"roadmap": roadmap["id"], "target": m["id"], "title": m["title"], "goal": m["goal"]}
        for m in milestones if not m["confirmed"] and m["work_done"]
    ]
    if milestones and all(m["confirmed"] for m in milestones) and not roadmap["objective"].get("confirmed"):
        pending.append({"roadmap": roadmap["id"], "target": "objective",
                        "title": roadmap["objective"]["text"],
                        "goal": roadmap["objective"]["success_test"]})
    return pending


def _evaluate(roadmap, project):
    milestones = [_evaluate_milestone(m, project) for m in roadmap["milestones"]]
    return {
        "id": roadmap["id"], "title": roadmap["title"], "state": roadmap["state"],
        "closed_reason": roadmap.get("closed_reason"), "objective": roadmap["objective"],
        "milestones": milestones, "parked": roadmap.get("parked", []),
        "pending_confirmations": _pending(roadmap, milestones),
        "next": _next_step(roadmap, milestones) if roadmap["state"] == "active" else None,
    }


def _unlisted(roadmap, active, project):
    """Live ideas and unfinished epics that no roadmap covers and this one hasn't parked."""
    refs = set()
    for r in active + [roadmap]:
        refs.update(ref for m in r["milestones"] for ref in m["items"])
    refs.update(p["item"] for p in roadmap.get("parked", []))
    covered = {e for ref in refs for e in project.covered_epics(ref)}

    ideas = []
    for entry in idea_store.list_ideas(project.root)["ideas"]:
        if entry["id"] in refs or entry["state"] == "discarded":
            continue
        info = project.idea(entry["id"])
        if entry["state"] == "promoted":
            if info["state"] not in ("active", "in_progress", "not_started"):
                continue
            covered.update(e["ref"] for e in info["epics"])
        ideas.append({"ref": entry["id"], "title": entry["title"], "idea_state": entry["state"]})

    epics = []
    for epic_id in project.epics:
        info = project.epic(epic_id)
        if epic_id not in covered and info["state"] in ("active", "in_progress", "not_started"):
            epics.append({"ref": epic_id, "title": info["title"], "state": info["state"]})
    return {"ideas": ideas, "epics": epics}


# ---------------------------------------------------------------------------
# Text rendering
# ---------------------------------------------------------------------------


def _item_progress(item):
    if item["state"] in FLAGGED:
        return item["state"].upper()
    if item["kind"] == "idea" and item["idea_state"] != "promoted":
        return f"idea {item['idea_state']}"
    text = f"{item['done_stories']}/{item['total_stories']} stories"
    if item["deferred_stories"]:
        text += f", {item['deferred_stories']} deferred"
    return text


def _item_line(item):
    box = "x" if item["state"] == "done" else " "
    title = f" {item['title']}" if item["title"] else ""
    return f"- [{box}] {item['ref']}{title} — {_item_progress(item)}"


def _milestone_status(m):
    if m["status"] == "confirmed":
        return f"confirmed {m['confirmed']}"
    if m["status"] == "reopened":
        return f"confirmed {m['confirmed']}, but its work is open again"
    return m["status"]


def _render_block(view):
    objective = view["objective"]
    confirmed = objective.get("confirmed")
    lines = [
        "## Progress",
        "",
        f"**Objective:** {objective['text']}",
        f"**Success test:** {objective['success_test']} "
        f"({'confirmed ' + confirmed if confirmed else 'not yet confirmed'})",
    ]
    if view["state"] == "closed":
        reason = f": {view['closed_reason']}" if view.get("closed_reason") else ""
        lines.append(f"**Closed**{reason}")
    for m in view["milestones"]:
        lines += ["", f"### {m['id']}: {m['title']} — {_milestone_status(m)}", "",
                  f"Goal: {m['goal']}", ""]
        lines += [_item_line(i) for i in m["items"]] or ["- (no items yet)"]
    if view["parked"]:
        lines += ["", "### Parked and cut", ""]
        lines += [f"- {p['item']} — {p['reason']}" for p in view["parked"]]
    return "\n".join(lines)


def _next_line(view):
    step = view["next"]
    return f"Next: {step['command']}  ({step['why']})"


def _full_text(view):
    lines = [f"{view['id']}: {view['title']} [{view['state']}]",
             f"Objective: {view['objective']['text']}"]
    for m in view["milestones"]:
        lines += ["", f"{m['id']} {m['title']} — {_milestone_status(m)} "
                      f"({m['done_items']}/{len(m['items'])} items done)",
                  f"  Goal: {m['goal']}"]
        lines += [f"  {_item_line(i)[2:]}" for i in m["items"]]
    if view["next"]:
        lines += ["", _next_line(view)]
    return "\n".join(lines)


def _summary_text(view):
    lines = [f"{view['id']}: {view['title']}"]
    for m in view["milestones"]:
        lines.append(f"  {m['id']} {m['title']} — {_milestone_status(m)} "
                     f"({m['done_items']}/{len(m['items'])} items done)")
    lines.append(f"  {_next_line(view)}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------


def _load(roadmap_id, root="."):
    path = _json_path(roadmap_id, root)
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    # Fail here, per roadmap, if the file has been damaged.
    data["id"], data["title"], data["state"], data["objective"]["text"]
    for m in data["milestones"]:
        m["id"], m["title"], m["goal"], list(m["items"])
    return data


def _load_all(root="."):
    """Every readable roadmap, plus a warning for each unreadable one."""
    directory = _roadmaps_dir(root)
    roadmaps, warnings = [], []
    if not directory.is_dir():
        return roadmaps, warnings
    for path in sorted(directory.iterdir()):
        if not (path.is_dir() and _ROADMAP_ID_RE.match(path.name)):
            continue
        try:
            data = _load(path.name, root)
            if data is not None:
                roadmaps.append(data)
        except Exception as exc:  # one broken roadmap must not hide the others
            warnings.append(f"{path.name}: could not read roadmap.json ({exc})")
    return roadmaps, warnings


def _next_roadmap_id(root="."):
    directory = _roadmaps_dir(root)
    numbers = [0]
    if directory.is_dir():
        numbers += [int(m.group(1)) for p in directory.iterdir()
                    for m in [_ROADMAP_ID_RE.match(p.name)] if m]
    return f"ROADMAP-{max(numbers) + 1:03d}"


def _write_block(view, root="."):
    """Replace the generated block in roadmap.md. Returns (changed, warning)."""
    path = _md_path(view["id"], root)
    if not path.exists():
        return False, f"{view['id']}: roadmap.md is missing"
    text = path.read_bytes().decode("utf-8")
    start, end = text.find(START_MARK), text.find(END_MARK)
    if text.count(START_MARK) != 1 or text.count(END_MARK) != 1 or end < start:
        return False, f"{view['id']}: roadmap.md markers are missing or damaged; left untouched"
    updated = text[: start + len(START_MARK)] + "\n" + _render_block(view) + "\n" + text[end:]
    if updated == text:
        return False, None
    path.write_bytes(updated.encode("utf-8"))
    return True, None


def _store(data, root="."):
    data["updated"] = _now()
    _json_path(data["id"], root).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    _, warning = _write_block(_evaluate(data, _Project(root)), root)
    result = {"success": True, "id": data["id"], "path": str(_md_path(data["id"], root))}
    if warning:
        result["warning"] = warning
    return result


# ---------------------------------------------------------------------------
# Writing commands
# ---------------------------------------------------------------------------


def _text(value, name, errors):
    text = " ".join(str(value or "").split())
    if not text:
        errors.append(f"{name} is required")
    if _MARK_PREFIX in text:
        errors.append(f"{name} must not contain roadmap markers")
    return text


def _absent(ref, project):
    """True when the referenced idea or epic itself is not there."""
    if ref.startswith("epic-"):
        return ref not in project.epics
    return "error" in idea_store.show(ref, project.root)


def _validate(spec, project, old=None):
    """Turn a user-supplied spec into stored content. Returns (content, errors)."""
    errors = []
    if not isinstance(spec, dict):
        return None, ["spec must be a JSON object"]
    old_milestones = {m["id"]: m for m in (old or {}).get("milestones", [])}

    objective = spec.get("objective") or {}
    content = {
        "title": _text(spec.get("title"), "title", errors),
        "objective": {
            "text": _text(objective.get("text"), "objective.text", errors),
            "success_test": _text(objective.get("success_test"), "objective.success_test", errors),
            "confirmed": None,
        },
        "milestones": [],
        "parked": [],
    }
    if old:
        before = old["objective"]
        if all(before.get(k) == content["objective"][k] for k in ("text", "success_test")):
            content["objective"]["confirmed"] = before.get("confirmed")

    milestones = spec.get("milestones") or []
    if not milestones:
        errors.append("at least one milestone is required")
    given = [str(m.get("id") or "") for m in milestones]
    numbers = [int(i[1:]) for i in given + list(old_milestones) if re.match(r"^M\d+$", i)]
    counter = max(numbers + [0])
    seen_ids, seen_refs = set(), {}

    for position, raw in enumerate(milestones, 1):
        mid = str(raw.get("id") or "")
        if not mid:
            counter += 1
            mid = f"M{counter}"
        elif not re.match(r"^M\d+$", mid):
            errors.append(f"milestone id '{mid}' must look like M1")
        if mid in seen_ids:
            errors.append(f"milestone id {mid} is used twice")
        seen_ids.add(mid)

        items = []
        for value in raw.get("items") or []:
            ref = normalize_ref(value)
            if ref is None:
                errors.append(f"{mid}: '{value}' is not an idea or epic ID")
                continue
            if _absent(ref, project):
                errors.append(f"{mid}: {ref} does not exist")
            if ref in seen_refs:
                errors.append(f"{ref} appears in both {seen_refs[ref]} and {mid}")
            seen_refs[ref] = mid
            items.append(ref)

        milestone = {
            "id": mid,
            "title": _text(raw.get("title"), f"milestone {position} title", errors),
            "goal": _text(raw.get("goal"), f"milestone {position} goal", errors),
            "items": items,
            "confirmed": None,
        }
        before = old_milestones.get(mid)
        if before and before["goal"] == milestone["goal"] and set(items) <= set(before["items"]):
            milestone["confirmed"] = before.get("confirmed")
        content["milestones"].append(milestone)

    for raw in spec.get("parked") or []:
        value = _text(raw.get("item"), "parked.item", errors)
        value = normalize_ref(value) or value
        if value in seen_refs:
            errors.append(f"{value} is both parked and in {seen_refs[value]}")
        content["parked"].append(
            {"item": value, "reason": _text(raw.get("reason"), f"reason for parking {value}", errors)}
        )

    return content, errors


def new(spec, root="."):
    if not (Path(root) / ".solution-factory" / "sequence.json").exists():
        return {"error": f"No scaffolded .solution-factory/ here; run {_cmd('ideate')} "
                         f"or {_cmd('bootstrap')} first"}
    content, errors = _validate(spec, _Project(root))
    if errors:
        return {"error": "; ".join(errors)}

    roadmap_id = _next_roadmap_id(root)
    data = {"id": roadmap_id, "title": content.pop("title"), "state": "active",
            "created": _now(), "updated": None, "closed_reason": None, **content}
    (_roadmaps_dir(root) / roadmap_id).mkdir(parents=True)
    _md_path(roadmap_id, root).write_text(
        f"# {roadmap_id}: {data['title']}\n\n{START_MARK}\n{END_MARK}\n\n"
        "## Where the product stands\n\n## Open questions\n\n## Decisions\n",
        encoding="utf-8",
    )
    return _store(data, root)


def _load_active(roadmap_id, root="."):
    try:
        data = _load(roadmap_id, root)
    except Exception as exc:
        return None, {"error": f"{roadmap_id}: could not read roadmap.json ({exc})"}
    if data is None:
        return None, {"error": f"Roadmap not found: {roadmap_id}"}
    if data["state"] != "active":
        return None, {"error": f"{roadmap_id} is closed"}
    return data, None


def save(roadmap_id, spec, root="."):
    """Replace a roadmap's editable content (used when revising)."""
    data, error = _load_active(roadmap_id, root)
    if error:
        return error
    content, errors = _validate(spec, _Project(root), old=data)
    if errors:
        return {"error": "; ".join(errors)}
    data.update(content)
    return _store(data, root)


def confirm(roadmap_id, target, root="."):
    """Record that the user says a milestone goal, or the objective, is met."""
    data, error = _load_active(roadmap_id, root)
    if error:
        return error
    if target.lower() == "objective":
        entry = data["objective"]
    else:
        entry = next((m for m in data["milestones"] if m["id"] == target.upper()), None)
        if entry is None:
            return {"error": f"{roadmap_id} has no milestone {target}"}
    entry["confirmed"] = date.today().isoformat()
    return dict(_store(data, root), confirmed=target, date=entry["confirmed"])


def close(roadmap_id, reason=None, root="."):
    data, error = _load_active(roadmap_id, root)
    if error:
        return error
    data["state"] = "closed"
    data["closed_reason"] = " ".join((reason or "").split()) or None
    return dict(_store(data, root), state="closed")


# ---------------------------------------------------------------------------
# Reading commands
# ---------------------------------------------------------------------------


def _covers(roadmap, epic_id, project):
    """IDs of the milestones that include this epic, directly or through an idea."""
    return [m["id"] for m in roadmap["milestones"]
            if any(epic_id in project.covered_epics(ref) for ref in m["items"])]


def status(root=".", roadmap_id=None, epic=None, summary=False):
    """Read-only progress report. 'text' is ready to print and may be empty."""
    roadmaps, warnings = _load_all(root)
    active = [r for r in roadmaps if r["state"] == "active"]
    if roadmap_id:
        chosen = [r for r in roadmaps if r["id"] == roadmap_id]
        if not chosen:
            return {"error": "; ".join(warnings) or f"Roadmap not found: {roadmap_id}"}
    else:
        chosen = active
    if not roadmaps:
        return {"roadmaps": [], "pending_confirmations": [], "warnings": warnings,
                "text": "\n".join(warnings)}
    project = _Project(root)

    if epic:
        epic_id = normalize_ref(epic) or epic
        finished = project.epic(epic_id)["state"] == "done"
        views, moved, blocks = [], [], []
        for r in chosen:
            ids = _covers(r, epic_id, project)
            if not ids:
                continue
            view = _evaluate(r, project)
            views.append(view)
            lines = [f"{r['id']}: {r['title']}"]
            for m in view["milestones"]:
                if m["id"] in ids:
                    moved.append({"roadmap": r["id"], "milestone": m["id"], "status": m["status"]})
                    lines.append(f"  {m['id']} {m['title']} — {_milestone_status(m)} "
                                 f"({m['done_items']}/{len(m['items'])} items done)")
            lines.append(f"  {_next_line(view)}" if view["next"] else "")
            blocks.append("\n".join(lines))
        return {
            "epic": epic_id, "epic_finished": finished, "moved": moved, "roadmaps": views,
            "pending_confirmations": [p for v in views for p in v["pending_confirmations"]],
            "warnings": warnings, "text": "\n".join(blocks),
        }

    views = [_evaluate(r, project) for r in chosen]
    render = _summary_text if summary else _full_text
    blocks = [render(v) for v in views]
    if not summary:
        for r, view in zip(chosen, views):
            if r["state"] == "active":
                view["unlisted"] = _unlisted(r, active, project)
        closed = [r["id"] for r in roadmaps if r["state"] == "closed"]
        if closed and not roadmap_id:
            blocks.append(f"Closed: {', '.join(closed)}")
        blocks += warnings
    return {
        "roadmaps": views,
        "pending_confirmations": [p for v in views for p in v["pending_confirmations"]],
        "warnings": warnings, "text": "\n\n".join(blocks),
    }


def refresh(epic, root="."):
    """Update the progress block after an epic finishes. Never fails the caller."""
    result = {"success": True, "refreshed": []}
    try:
        roadmaps, warnings = _load_all(root)
        if roadmaps:
            project = _Project(root)
            epic_id = normalize_ref(epic) or epic
            if project.epic(epic_id)["state"] == "done":
                for r in roadmaps:
                    try:
                        if r["state"] != "active" or not _covers(r, epic_id, project):
                            continue
                        changed, warning = _write_block(_evaluate(r, project), root)
                        if changed:
                            result["refreshed"].append(r["id"])
                        if warning:
                            warnings.append(warning)
                    except Exception as exc:
                        warnings.append(f"{r['id']}: {exc}")
        if warnings:
            result["warning"] = "; ".join(warnings)
    except Exception as exc:
        result["warning"] = f"roadmap refresh skipped: {exc}"
    return result


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _read_spec(source):
    raw = sys.stdin.read() if source == "-" else Path(source).read_text(encoding="utf-8")
    return json.loads(raw)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Manage roadmaps")
    parser.add_argument("command", choices=["new", "save", "status", "refresh", "confirm", "close"])
    parser.add_argument("roadmap_id", nargs="?", help="Roadmap ID (e.g., ROADMAP-001)")
    parser.add_argument("target", nargs="?", help="For confirm: a milestone ID or 'objective'")
    parser.add_argument("--spec", help="JSON spec file, or - for stdin (new, save)")
    parser.add_argument("--epic", help="Epic ID (status, refresh)")
    parser.add_argument("--summary", action="store_true", help="Short status")
    parser.add_argument("--reason", help="Why the roadmap is being closed")
    parser.add_argument("--root", default=".", help="Project root")
    args = parser.parse_args(argv)

    rid = args.roadmap_id.upper() if args.roadmap_id else None
    try:
        if args.command in ("new", "save"):
            if not args.spec or (args.command == "save" and not rid):
                result = {"error": f"{args.command} needs --spec" + (" and a roadmap ID" if args.command == "save" else "")}
            else:
                spec = _read_spec(args.spec)
                result = new(spec, args.root) if args.command == "new" else save(rid, spec, args.root)
        elif args.command == "status":
            result = status(args.root, rid, args.epic, args.summary)
        elif args.command == "refresh":
            result = refresh(args.epic, args.root) if args.epic else {"success": True, "refreshed": [], "warning": "refresh needs --epic"}
        elif args.command == "confirm":
            if not rid or not args.target:
                result = {"error": "confirm needs a roadmap ID and a milestone ID or 'objective'"}
            else:
                result = confirm(rid, args.target, args.root)
        else:
            result = close(rid, args.reason, args.root) if rid else {"error": "close needs a roadmap ID"}
    except Exception as exc:
        result = {"error": str(exc)}

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if "error" in result else 0


if __name__ == "__main__":
    sys.exit(main())
