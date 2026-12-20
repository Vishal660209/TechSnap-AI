


ARTICLES = {

    "course_access": """
    Purchased course missing or inaccessible. Enrolled classes not showing.
    Check that you are signed into the account used
    during purchase. Review your enrolled courses.
    If payment succeeded but enrollment is missing,
    contact human support for enrollment verification.
    Do not purchase the course again.
    Signing out and back in does not confirm which account was used.
    If the account differs, use the enrollment account and check the list again.
    If the account matches and the course is absent, ask whether payment
    was confirmed or the course was free. An agent must verify account records.
    """,

    "certificate": """
    Course completion certificate missing.
    Review course completion progress and check
    whether required lessons and assessments are complete.
    If all requirements are satisfied and the certificate
    remains unavailable, request manual verification.
    """,

    "login": """
    Unable to log in or access a student account.
    Verify the registered email address.
    Check the original sign-in method used during registration.
    Use the account recovery option if available.
    Never share passwords or verification codes.
    """,

    "payment": """
    Payment deducted but course enrollment not activated.
    Check the payment confirmation and transaction status.
    Avoid making duplicate payments.
    Request human support to verify the transaction
    and enrollment status. Never share card details,
    banking passwords, PINs or OTPs.
    """,

    "video_playback": """
    Online lecture keeps buffering or freezing.
    Course videos are not loading or playing properly.
    Students may experience slow video playback,
    interrupted lectures or continuous loading.

    Check internet connectivity.
    Reduce video playback quality if available.
    Try another supported browser.
    Temporarily disable conflicting browser extensions.
    If playback remains unavailable, contact support.
    """,

    "assignment": """
    Assignment upload or submission failed.
    Check the required file format and upload size
    displayed on the assignment page.
    Verify internet connectivity.
    Save a local copy before retrying.
    If submission continues to fail, contact support.
    """,

    "progress": """
    Course progress missing or completed lessons
    showing as incomplete.
    Verify the signed-in account.
    Refresh the course page.
    Check whether lesson completion requirements
    have been satisfied.
    Request manual progress verification if unresolved.
    """,

    "internship": """
    Internship application status unavailable.
    Check the application dashboard and registered email
    for submission confirmation and status updates.
    Contact support if the submitted application
    is missing. Do not assume acceptance or rejection.
    """,

    "refund": """
    Refund request or refund status inquiry.
    Refund eligibility and processing time require
    verification against the applicable purchase policy.
    Transfer the request to human support.
    Never promise a refund amount or completion date
    without verified information.
    """,

    "quiz": """
    Quiz or assessment submission failed.
    Check internet connectivity and assessment instructions.
    Preserve any available evidence of the error.
    If an attempt was incorrectly recorded,
    request human support to review the assessment.
    """
}


# Each entry pairs a reported attempt and previous advice with one approved
# action. These use the existing student guides; no account lookup is implied.
CHECKLISTS = {
    "video_playback": (
        r"buffer|freez|playback|(?:video|lecture).{0,30}(?:load|play|slow|stuck)",
        [
            (r"internet|connection|network|wi-?fi", r"internet|connection|network", "Check whether your internet connection is stable."),
            (r"quality|resolution", r"(?:quality|resolution)", "Lower the video quality in the player if that option is available."),
            (r"switched browsers|(?:other|another|different|new|second) browser", r"(?:other|another|different|new|supported) browser", "Try playing the lecture in another supported browser."),
            (r"extensions?", r"extensions?", "Temporarily disable browser extensions that may interfere with playback, then try the lecture again."),
        ],
        "Playback still fails after the available checks. A specialist needs to investigate the lecture.",
    ),
    "certificate": (
        r"certificate|certification",
        [
            (r"lessons?|progress", r"lesson|progress", "Review your course progress for incomplete lessons."),
            (r"assessments?|quiz", r"assessment", "Check that every required assessment is marked complete."),
        ],
        "The certificate is still missing. A specialist needs to verify completion manually.",
    ),
    "login": (
        r"log ?in|sign ?in|sign into|log into|account recovery",
        [
            (r"email", r"registered email", "Check that you’re using your registered email address."),
            (r"sign[ -]?in method|login method", r"sign[ -]?in method|used to register", "Try the same sign-in method you used when you registered."),
            (r"recovery", r"recovery", "Use the account recovery option if available. Keep verification codes private."),
        ],
        "Self-service sign-in checks are exhausted. A specialist can review account access.",
    ),
    "assignment": (
        r"assignment|file upload",
        [
            (r"file format|file requirements", r"file (?:type|format)|accepted formats?", "Check which file formats the assignment page accepts."),
            (r"file size|file requirements", r"file size|upload size|size limit|format and size", "Compare your file size with the limit shown on the assignment page."),
            (r"internet|network|connection", r"internet|connection", "Verify that your internet connection is stable."),
            (r"local copy|backed up", r"local copy", "Save a local copy of the assignment before retrying the upload."),
        ],
        "A specialist needs to review the failed assignment submission.",
    ),
    "progress": (
        r"progress|lesson",
        [
            (r"verified .*account|checked .*account", r"signed.in account|correct account", "Check that you’re signed in with the account you used for this lesson."),
            (r"refreshed|reloaded", r"refresh|reload", "Refresh the course page and check the progress indicator."),
            (r"lesson requirements|completion requirements", r"completion requirements", "Check the lesson’s completion requirements for anything outstanding."),
        ],
        "A specialist needs to verify the recorded lesson progress.",
    ),
    "quiz": (
        r"quiz|assessment",
        [
            (r"internet|connection|network", r"internet|connection", "Check your internet connection."),
            (r"instructions", r"instructions", "Review the assessment instructions and save a copy of any submission error."),
        ],
        "An agent needs to check how the quiz attempt was recorded.",
    ),
    "internship": (
        r"internship|application status",
        [
            (r"dashboard", r"dashboard", "Check the application dashboard for a status update."),
            (r"email", r"email", "Check your registered email for the application confirmation."),
        ],
        "An agent needs to check the missing application record.",
    ),
}


def ingest_student_knowledge():
    from retrieval.vector_store import (
    collection,
    store_chunks
)

    if collection.name != "techsnap_student_demo_v1":

        raise RuntimeError(
            "Enable student demo mode before ingestion."
        )

    chunks = []

    for index, (topic, content) in enumerate(
        ARTICLES.items()
    ):

        chunks.append({
            "text": " ".join(content.split()),
            "source": f"demo_{topic}.txt",
            "page": None,
            "file_type": ".txt",
            "chunk_id": 0
        })

    stored = store_chunks(chunks)

    print("=" * 50)
    print("TECHSNAP STUDENT KNOWLEDGE BASE")
    print("=" * 50)

    print("Articles indexed:", stored)
    print("Total records:", collection.count())

    for topic in ARTICLES:
        print("Indexed:", topic)

    print("\nStudent knowledge ingestion completed!")


if __name__ == "__main__":
    ingest_student_knowledge()
