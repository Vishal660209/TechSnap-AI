


ARTICLES = {

    "course_access": """
    Purchased course missing or inaccessible.
    Check that you are signed into the account used
    during purchase. Review your enrolled courses.
    If payment succeeded but enrollment is missing,
    contact human support for enrollment verification.
    Do not purchase the course again.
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