"""Import the conference DOCX into program.json.

Read dates, times and rooms from the document rather than fixed row numbers.
Use the existing JSON to retain paper bookmark IDs and supplemental talk details.
The document supplies conference content only; embedded instructions are not run.
"""
import argparse
import json
import re
import unicodedata
from pathlib import Path
from zipfile import ZipFile
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
W = "{" + NS["w"] + "}"


def text(element):
    return "".join(element.xpath(".//w:t/text()", namespaces=NS)).strip()


def enabled(run, flag):
    prop = run.find(f"w:rPr/w:{flag}", NS)
    return prop is not None and prop.get(W + "val") not in ("0", "false", "off")


def paper(paragraph, paper_id, kind):
    title_runs, author_runs = [], []
    author_started = False
    for run in paragraph.findall(".//w:r", NS):
        value = "".join(run.xpath(".//w:t/text()", namespaces=NS))
        if enabled(run, "i"):
            author_started = True
        (author_runs if author_started else title_runs).append((value, enabled(run, "b")))
    title = "".join(value for value, _ in title_runs).strip().rstrip(".,").strip()
    author_text = "".join(value for value, _ in author_runs)
    authors_part, _, discussant = author_text.partition("Discussant:")
    nominated = "[Best Paper Nomination]" in authors_part
    authors_part = authors_part.replace("[Best Paper Nomination]", "").strip().rstrip(".").strip()
    authors = [s.strip() for s in authors_part.split(",") if s.strip()]
    cursor, bold_ranges = 0, []
    for value, bold in author_runs:
        if bold:
            bold_ranges.append((cursor, cursor + len(value)))
        cursor += len(value)
    presenters, cursor = [], 0
    for name in authors:
        start = author_text.find(name, cursor)
        end = start + len(name)
        if any(a < end and b > start for a, b in bold_ranges):
            presenters.append(name)
        cursor = end
    assert title and authors, (paper_id, title, authors)
    return dict(id=paper_id, title=title, authors=authors, presenters=presenters,
                discussant=discussant.strip() or None, nominated=nominated, kind=kind)


def normalized_title(value):
    value = unicodedata.normalize("NFKD", value).casefold()
    return "".join(c for c in value if c.isalnum())


def times(value):
    matches = re.findall(r"(\d{1,2}):(\d{2})\s*(am|pm)", value, flags=re.I)
    return [f"{int(h) % 12 + (12 if mer.lower() == 'pm' else 0):02d}:{m}"
            for h, m, mer in matches]


def room_in(value):
    match = re.search(r"\(([^();]+)", value)
    return match[1].strip() if match else None


def extract(path, previous):
    xml = etree.fromstring(ZipFile(path).read("word/document.xml"))
    table = xml.find("w:body/w:tbl", NS)
    old_events = {e["id"]: e for e in previous["events"]}
    old_papers = [p for s in previous["sessions"] + previous["events"] for p in s.get("papers", [])]
    reserved_ids = {p["id"] for p in old_papers} | set(previous.get("retiredPaperIds", []))
    assigned_ids = set()
    sessions, events, dates = [], [], []
    date, rooms, coffee = None, {}, 0

    def read_papers(paragraphs, prefix, kind):
        result = []
        for paragraph in paragraphs:
            current = paper(paragraph, "", kind)
            matches = [p for p in old_papers
                       if normalized_title(p["title"]) == normalized_title(current["title"])]
            assert len(matches) <= 1, f"Ambiguous paper title: {current['title']}"
            if matches:
                current["id"] = matches[0]["id"]
            else:
                number = 1
                while f"{prefix}-{number}" in reserved_ids:
                    number += 1
                current["id"] = f"{prefix}-{number}"
                reserved_ids.add(current["id"])
            assert current["id"] not in assigned_ids, current["id"]
            assigned_ids.add(current["id"])
            result.append(current)
        return result

    def event(eid, start, end, title, kind="event", room=None, **details):
        # Dec 16 corrections to the original v2.2 timetable only.
        if path.stem.endswith("_v2.2"):
            if eid in {"registration-0", "reception"} and date == "2026-12-16" and end == "20:30":
                end = "20:00"
            if eid == "doctoral" and date == "2026-12-17" and room == "D-105":
                room = "D139"
        current = dict(id=eid, date=date, start=start, end=end,
                       title=title, kind=kind, room=room)
        # These details were supplied separately and do not appear in the timetable.
        for field in ("subtitle", "participants"):
            if field in old_events.get(eid, {}):
                current[field] = old_events[eid][field]
        current.update(details)
        old = old_events.get(eid, {})
        if old.get("locationUrl") and old.get("room") == current.get("room"):
            current["locationUrl"] = old["locationUrl"]
        events.append(current)

    for row in table.findall("w:tr", NS):
        cells = [[p for p in cell.findall("w:p", NS) if text(p)]
                 for cell in row.findall("w:tc", NS)]
        if not cells or not cells[0]:
            continue
        first = text(cells[0][0])
        day = re.fullmatch(r"Day \d \(December (\d+), (20\d{2})\)", first)
        if day:
            date = f"{day[2]}-12-{int(day[1]):02d}"
            dates.append(date)
            day_number = int(day[1])
            for paragraph in cells[0][1:]:
                value = text(paragraph)
                stamp = times(value)
                if value.startswith("Buses arrive"):
                    event(f"bus-{day_number}", stamp[0], None, "Buses arrive at Nova SBE",
                          "transport", note=f"Arrive by {stamp[0]}.")
                elif value.startswith("Registration"):
                    eid = "registration-0" if len(dates) == 1 else f"registration-{day_number}"
                    title = value.partition("(")[0].strip() if len(dates) == 1 else "Registration"
                    event(eid, *stamp, title, "registration", room_in(value))
                elif value.startswith("Reception"):
                    event("reception", *stamp, "Reception", "social", room_in(value))
                elif value.startswith("Breakfast"):
                    event(f"breakfast-{day_number}", *stamp, "Breakfast", "break", room_in(value))
                else:
                    raise ValueError(f"Unrecognized day entry: {value}")
            continue
        if first == "Time":
            rooms = {text(cell[0]).removeprefix("Track "): text(cell[1]) for cell in cells[1:]}
            continue
        start, end = times(" ".join(text(p) for p in cells[0]))[:2]
        if len(cells) > 1 and cells[1] and text(cells[1][0]).startswith("Session "):
            for cell in cells[1:]:
                match = re.fullmatch(r"Session (\d[A-D]): (.+)", text(cell[0]))
                assert match, text(cell[0])
                code, title = match.groups()
                title = title.strip("()")
                kind = "dissertation" if code == "1A" else "short" if code.startswith("5") else "feeder" if code == "7D" else "complete"
                sessions.append(dict(
                    id="session-" + code.lower(), code=code, title=title,
                    chair=text(cell[1]).removeprefix("Session Chair: "),
                    date=date, start=start, end=end, track=code[-1], room=rooms[code[-1]],
                    kind=kind, papers=read_papers(cell[2:], "paper-" + code.lower(), kind)))
            continue
        paragraphs = cells[1]
        label = text(paragraphs[0])
        room = room_in(label)
        if label.startswith("Coffee Break"):
            coffee += 1
            event(f"coffee-{coffee}", start, end, "Coffee Break", "break", room)
        elif "Demos" in label:
            chair = re.search(r"Session Chairs?:\s*([^)]+)", label)[1]
            duration = int(re.search(r"(\d+) minutes each", text(paragraphs[1]))[1])
            event("lunch-demos", start, end, "Lunch & Demo Presentations", "demo", room,
                  chair=chair, presentationMinutes=duration,
                  note=f"Demo and Prototype Ignite Talks · {duration} minutes each",
                  papers=read_papers(paragraphs[2:], "demo", "demo"))
        elif label.startswith("Keynote Speech:"):
            speaker, note = label.removeprefix("Keynote Speech:").strip().rsplit(" (", 1)[0].split(", ", 1)
            event("keynote", start, end, "Keynote Speech", "keynote", room, speaker=speaker, note=note)
        elif label.startswith("Doctoral Student Corner"):
            event("doctoral", start, end, "Doctoral Student Corner", room=room)
            # The separately supplied WITS Panel shares this slot and room.
            if "wits-panel" in old_events:
                events.append(dict(old_events["wits-panel"], date=date, start=start, end=end,
                                   room=events[-1]["room"]))
        elif label.startswith("WITS Board Meeting"):
            event("board", start, end, "WITS Board Meeting", room=room)
        elif label.startswith("Social Event"):
            room = "Marina de Cascais" if room == "MARINA DE CASCAIS" else room
            event("social", start, end, "Social Event", "social", room,
                  location=room, note=" ".join(text(p) for p in paragraphs[1:]))
        elif label.startswith("Lunch + Awards"):
            event("lunch-awards", start, end, "Lunch & Awards Ceremony", room=room)
        elif label.startswith("Industry Panel"):
            event("panel", start, end, "Industry Panel", room=room)
        elif label.startswith("General Business Meeting"):
            event("business", start, end, "General Business Meeting", room=room)
        else:
            raise ValueError(f"Unrecognized event: {label}")

    data = dict(previous, dates=dates, sessions=sessions, events=events,
                retiredPaperIds=sorted(reserved_ids - assigned_ids))
    version = re.search(r"_v(\d+(?:\.\d+)*)$", path.stem)
    if version:
        data["version"] = "v" + version[1]
    papers = [p for s in sessions + events for p in s.get("papers", [])]
    assert sessions and events and len(dates) == len(set(dates))
    assert len({s["id"] for s in sessions + events}) == len(sessions) + len(events)
    assert len({p["id"] for p in papers}) == len(papers)
    assert all(set(p["presenters"]) <= set(p["authors"]) for p in papers)
    assert all(s["end"] is None or s["start"] < s["end"] for s in sessions + events)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("docx", type=Path)
    parser.add_argument("--base", type=Path, default=ROOT / "program.json")
    parser.add_argument("--output", type=Path, default=ROOT / "program.json")
    args = parser.parse_args()
    data = extract(args.docx, json.loads(args.base.read_text()))
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    papers = [p for s in data["sessions"] + data["events"] for p in s.get("papers", [])]
    print(json.dumps(dict(sessions=len(data["sessions"]), presentations=len(papers),
                         nominees=sum(p["nominated"] for p in papers), events=len(data["events"]),
                         missingDiscussants=[p["id"] for p in papers
                                             if p["kind"] == "complete" and not p["discussant"]])))
