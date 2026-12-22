"""Map APIDIS clock annotations to half-open ten-second windows."""
from datetime import datetime
from decimal import Decimal
from xml.etree import ElementTree


TYPES = {"Ball-back-to-court": "恢复比赛", "Rebound": "篮板", "Foul": "犯规",
         "Lost-ball": "失误", "Player-exchange": "换人", "Ball-out-of-bound": "出界",
         "Violation": "违例", "Throw": "投篮"}
SHOTS = {"Layup": "上篮", "Jump-shot": "跳投", "Free-throw": "罚球",
         "Three-point-field-goal": "三分"}


def read_events(directory):
    events = []
    for q in range(1, 5):
        file = directory / f"20080409Quarter{q}.events.xml"
        if not file.is_file():
            continue
        for clock in ElementTree.parse(file).iter("Clock-event"):
            timestamp = Decimal(clock.attrib["Timestamp"].replace(",", "").rstrip("s"))
            for action in clock:
                if action.tag not in TYPES:
                    continue
                name = TYPES[action.tag]
                if action.tag == "Throw":
                    name = next((v for k, v in SHOTS.items() if action.get(k) == "YES"), name)
                if action.get("Traveling") == "YES":
                    name = "走步"
                events.append((timestamp, q, action.tag, name, action.get("Score", "")))
    return sorted(events)


def in_clip(events, pair, time, duration):
    start = int(datetime.fromisoformat(f"2008-04-09T{time}+02:00").timestamp())
    return [dict(pair_id=pair, quarter=q, second=float(t-start), action=action,
                 label=name, score=score)
            for t, q, action, name, score in events if start <= t < start + duration]
