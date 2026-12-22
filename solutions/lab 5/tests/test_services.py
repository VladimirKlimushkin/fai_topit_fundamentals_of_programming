import pytest

from course_tracker.exceptions import ValidationError, DuplicateError, NotFoundError
from course_tracker.services import CourseTracker


def _make_tracker():
    t = CourseTracker()
    t.add_student("s001", "Анна Смирнова", "P3120")
    t.add_student("s002", "Борис Петров", "P3120")
    t.add_laboratory("lab_01", "Базовые типы", 100.0, "2026-10-15", tags=["python", "types"])
    t.add_laboratory("lab_02", "Коллекции", 50.0, "2026-10-20", tags=["collections"])
    return t


def test_add_and_get_student():
    t = _make_tracker()
    s = t.get_student("s001")
    assert s.full_name == "Анна Смирнова"


def test_rejects_duplicate_student_id():
    t = _make_tracker()
    with pytest.raises(DuplicateError):
        t.add_student("s001", "Другой", "P3121")


def test_student_not_found():
    t = _make_tracker()
    with pytest.raises(NotFoundError):
        t.get_student("unknown")


def test_add_laboratory_and_search():
    t = _make_tracker()
    found = t.search_laboratories("python")
    assert len(found) == 1
    assert found[0].lab_id == "lab_01"


def test_submit_rejects_unknown_student():
    t = _make_tracker()
    with pytest.raises(NotFoundError):
        t.submit("unknown", "lab_01", 50)


def test_submit_rejects_score_out_of_range():
    t = _make_tracker()
    with pytest.raises(ValidationError):
        t.submit("s001", "lab_01", 150)


def test_submit_assigns_attempt_number():
    t = _make_tracker()
    first = t.submit("s001", "lab_01", 80)
    second = t.submit("s001", "lab_01", 90)
    assert first.attempt == 1
    assert second.attempt == 2


def test_best_and_average_score():
    t = _make_tracker()
    t.submit("s001", "lab_01", 80)
    t.submit("s001", "lab_01", 90)
    assert t.best_score("s001") == 90
    assert t.average_score("s001") == pytest.approx(85.0)


def test_average_score_no_submissions():
    t = _make_tracker()
    assert t.average_score("s002") == 0.0


def test_missing_labs():
    t = _make_tracker()
    t.submit("s001", "lab_01", 80)
    missing = t.missing_labs("s001")
    assert [l.lab_id for l in missing] == ["lab_02"]


def test_missing_labs_all_done():
    t = _make_tracker()
    t.submit("s001", "lab_01", 80)
    t.submit("s001", "lab_02", 40)
    assert t.missing_labs("s001") == []


def test_rating_orders_students():
    t = _make_tracker()
    t.submit("s001", "lab_01", 80)
    t.submit("s002", "lab_01", 90)
    rated = t.rating()
    assert rated[0][0] == "s002"
    assert rated[0][1] >= rated[1][1]


def test_accept_and_reject_submission():
    t = _make_tracker()
    t.submit("s001", "lab_01", 80)
    t.accept_submission("s001", "lab_01", 1)
    assert t.find_submission("s001", "lab_01", 1).status == "accepted"
    t.reject_submission("s001", "lab_01", 1, "плохо")
    assert t.find_submission("s001", "lab_01", 1).status == "rejected"


def test_submission_not_found():
    t = _make_tracker()
    with pytest.raises(NotFoundError):
        t.find_submission("s001", "lab_01", 1)


def test_history_returns_submissions():
    t = _make_tracker()
    t.submit("s001", "lab_01", 80)
    t.submit("s001", "lab_02", 40)
    history = t.history("s001")
    assert len(history) == 2


def test_generator_is_independent():
    t = _make_tracker()
    t.submit("s001", "lab_01", 80)
    gen1 = t.student_submissions("s001")
    gen2 = t.student_submissions("s001")
    assert next(gen1).attempt == 1
    assert next(gen2).attempt == 1


def test_undo_restores_snapshot():
    t = _make_tracker()
    t.snapshot()
    t.submit("s001", "lab_01", 80)
    t.undo()
    assert t.history("s001") == []


def test_undo_without_snapshot_raises():
    t = _make_tracker()
    with pytest.raises(ValidationError):
        t.undo()


def test_report_student_structure():
    t = _make_tracker()
    t.submit("s001", "lab_01", 80)
    report = t.report_student("s001")
    assert report["attempts"] == 1
    assert report["best_score"] == 80
    assert "lab_02" in [l.lab_id for l in report["missing"]]


def test_top_returns_leaders():
    t = _make_tracker()
    t.submit("s001", "lab_01", 80)
    t.submit("s002", "lab_01", 80)
    leaders = t.top(5)
    assert len(leaders) == 2
    assert all(score == 80 for _, score in leaders)


def test_list_students_sorted_by_group():
    t = _make_tracker()
    ordered = t.list_students(sort_by="group")
    ids = [s.student_id for s in ordered]
    assert ids == ["s001", "s002"]
