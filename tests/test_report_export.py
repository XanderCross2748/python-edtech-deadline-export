from src.report_export import LearnerDeadline, report_rows


def test_report_marks_missing_submission_as_due():
    rows = report_rows([LearnerDeadline("Jon", "Algebra I", "2026-09-15", False)])
    assert rows == [{"learner": "Jon", "course": "Algebra I", "due_date": "2026-09-15", "status": "due"}]

