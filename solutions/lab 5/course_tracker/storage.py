import csv
import json
import os
import tempfile
from datetime import date, datetime

from .exceptions import CourseTrackerError


class StorageError(CourseTrackerError):
    """Ошибка чтения/записи хранилища."""


def _iso(value):
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return value


def _parse_date(value):
    if not value:
        return None
    if isinstance(value, date):
        return value
    return date.fromisoformat(value)


def _parse_datetime(value):
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(value)


def _student_to_dict(student):
    return {
        "student_id": student.student_id,
        "full_name": student.full_name,
        "group": student.group,
        "registered_at": _iso(student.registered_at),
        "active": student.active,
    }


def _student_from_dict(data):
    from .models import Student
    return Student(
        student_id=data["student_id"],
        full_name=data["full_name"],
        group=data.get("group", ""),
        registered_at=_parse_date(data.get("registered_at")),
        active=bool(data.get("active", True)),
    )


def _lab_to_dict(lab):
    return {
        "lab_id": lab.lab_id,
        "title": lab.title,
        "description": lab.description,
        "max_score": lab.max_score,
        "deadline": _iso(lab.deadline),
        "tags": sorted(lab.tags),
    }


def _lab_from_dict(data):
    from .models import Laboratory
    return Laboratory(
        lab_id=data["lab_id"],
        title=data["title"],
        description=data.get("description", ""),
        max_score=float(data.get("max_score", 0)),
        deadline=_parse_date(data.get("deadline")),
        tags=set(data.get("tags", [])),
    )


def _submission_to_dict(sub):
    return {
        "student_id": sub.student_id,
        "laboratory_id": sub.laboratory_id,
        "attempt": sub.attempt,
        "score": sub.score,
        "created_at": _iso(sub.created_at),
        "comment": sub.comment,
        "status": sub.status,
    }


def _submission_from_dict(data):
    from .models import Submission
    return Submission(
        student_id=data["student_id"],
        laboratory_id=data["laboratory_id"],
        attempt=int(data["attempt"]),
        score=float(data["score"]),
        created_at=_parse_datetime(data.get("created_at")),
        comment=data.get("comment", ""),
        status=data.get("status", "submitted"),
    )


def save_state_json(tracker, path):
    data = {
        "students": [_student_to_dict(s) for s in tracker.students.values()],
        "laboratories": [_lab_to_dict(l) for l in tracker.laboratories.values()],
        "submissions": [_submission_to_dict(s) for s in tracker.submissions],
    }
    _atomic_write_json(path, data)


def load_state_json(tracker, path):
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    tracker.students = {
        s.student_id: s for s in (_student_from_dict(d) for d in data.get("students", []))
    }
    tracker.laboratories = {
        l.lab_id: l for l in (_lab_from_dict(d) for d in data.get("laboratories", []))
    }
    tracker.submissions = [_submission_from_dict(d) for d in data.get("submissions", [])]


def _atomic_write_json(path, data):
    directory = os.path.dirname(os.path.abspath(path)) or "."
    os.makedirs(directory, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)
    except Exception:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def export_students_csv(tracker, path):
    directory = os.path.dirname(os.path.abspath(path)) or "."
    os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["student_id", "full_name", "group", "registered_at", "active"])
        for s in tracker.students.values():
            writer.writerow([s.student_id, s.full_name, s.group,
                             s.registered_at.isoformat(), s.active])


def export_submissions_csv(tracker, path):
    directory = os.path.dirname(os.path.abspath(path)) or "."
    os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["student_id", "laboratory_id", "attempt", "score",
                         "created_at", "comment", "status"])
        for s in tracker.submissions:
            writer.writerow([s.student_id, s.laboratory_id, s.attempt, s.score,
                             s.created_at.isoformat(), s.comment, s.status])


def import_students_csv(tracker, path):
    accepted = 0
    rejected = []
    with open(path, "r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row_num, row in enumerate(reader, start=2):
            try:
                tracker.add_student(
                    row["student_id"], row["full_name"], row.get("group", ""))
                accepted += 1
            except Exception as exc:
                rejected.append((row_num, str(exc)))
    return accepted, rejected


def import_submissions_csv(tracker, path):
    accepted = 0
    rejected = []
    with open(path, "r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row_num, row in enumerate(reader, start=2):
            try:
                tracker.submit(
                    row["student_id"], row["laboratory_id"],
                    float(row["score"]), row.get("comment", ""))
                accepted += 1
            except Exception as exc:
                rejected.append((row_num, str(exc)))
    return accepted, rejected
