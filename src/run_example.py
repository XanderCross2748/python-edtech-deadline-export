from report_export import InfraiClient, LearnerDeadline, create_export


def main() -> None:
    deadlines = [
        LearnerDeadline("Amina", "Algebra I", "2026-09-15", True),
        LearnerDeadline("Jon", "Algebra I", "2026-09-15", False),
    ]
    result = create_export(InfraiClient(), "edtech-course-reports", deadlines)
    print("Download link:", result["download_url"])
    print("PDF generated:", bool(result["pdf"]))


if __name__ == "__main__":
    main()

