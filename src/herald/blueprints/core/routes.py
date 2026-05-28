import datetime

from flask import jsonify, render_template, request, Response

from herald.blueprints.core import bp
from herald.db import db
from herald.models import Newsletter
from herald.models.submission import Submission, DISPATCH_MIN_CHARS, DISPATCH_MAX_CHARS


@bp.route("/health")
def health():
    try:
        db.session.execute(db.text("SELECT 1"))
        db_status = "connected"
    except Exception as exc:
        db_status = str(exc)

    from herald import uptime_seconds

    return jsonify(
        status="ok" if db_status == "connected" else "degraded",
        db=db_status,
        uptime_seconds=round(uptime_seconds(), 1),
    )


@bp.route("/")
def today():
    from herald.compose import compose_page

    target_date = datetime.date.today()

    newsletter = db.session.execute(
        db.select(Newsletter).filter_by(date=target_date)
    ).scalar_one_or_none()

    if newsletter is None:
        last = db.session.execute(
            db.select(Newsletter).order_by(Newsletter.edition_no.desc())
        ).scalars().first()
        edition_no = (last.edition_no + 1) if last else 1

        newsletter = Newsletter(
            date=target_date,
            edition_no=edition_no,
            headline="The Khalkedon Herald",
            body="",
        )
        db.session.add(newsletter)
        db.session.flush()

        newsletter.body = compose_page(
            date=target_date, edition_no=edition_no, issue_id=newsletter.id,
        )
        db.session.commit()

    return render_template("today.html", body=newsletter.body)


@bp.route("/draft")
def draft():
    """Always compose a fresh page — never cached, never saved."""
    from herald.compose import compose_page

    body = compose_page(date=datetime.date.today(), edition_no=0)
    return render_template("today.html", body=body)


@bp.route("/draft.txt")
@bp.route("/draft.bin")
def draft_bin():
    """Compose a fresh page and return it as a downloadable ESC/P file."""
    from herald.compose import compose_page, _fetch_all
    from herald.render_escp import render_escp

    today = datetime.date.today()
    data = _fetch_all(today)
    body = compose_page(date=today, edition_no=0)
    escp = render_escp(body, cartoon=data.get("cartoon"))

    ext = "txt" if request.path.endswith(".txt") else "bin"
    filename = f"herald-{today.isoformat()}.{ext}"
    return Response(
        escp,
        content_type="application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@bp.route("/draft-v2")
def draft_v2():
    """Preview the v2 enhanced layout — same text, annotated with effects."""
    from herald.compose import compose_page
    from herald.render_escp_v2 import annotate_v2_html

    body = compose_page(date=datetime.date.today(), edition_no=0)
    body_html = annotate_v2_html(body)
    return render_template("today_v2.html", body_html=body_html)


@bp.route("/draft-v2.txt")
@bp.route("/draft-v2.bin")
def draft_v2_bin():
    """Compose a fresh page with enhanced ESC/P formatting (v2)."""
    from herald.compose import compose_page, _fetch_all
    from herald.render_escp_v2 import render_escp_v2

    today = datetime.date.today()
    data = _fetch_all(today)
    body = compose_page(date=today, edition_no=0)
    escp = render_escp_v2(body, cartoon=data.get("cartoon"))

    ext = "txt" if request.path.endswith(".txt") else "bin"
    filename = f"herald-v2-{today.isoformat()}.{ext}"
    return Response(
        escp,
        content_type="application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@bp.route("/issues")
def issues():
    newsletters = db.session.execute(
        db.select(Newsletter).order_by(Newsletter.date.desc())
    ).scalars().all()

    return render_template("issues.html", issues=newsletters)


@bp.route("/preview")
@bp.route("/preview/<date_str>")
def preview(date_str: str | None = None):
    if date_str is None:
        target_date = datetime.date.today()
    else:
        try:
            target_date = datetime.date.fromisoformat(date_str)
        except ValueError:
            return Response(
                "Alas! The date thou hast provided is not of recognisable form.\n"
                "The scribes of Khalkedon require the format YYYY-MM-DD.\n",
                status=400,
                content_type="text/plain; charset=utf-8",
            )

    if target_date > datetime.date.today():
        return Response(
            "Patience, dear reader!\n\n"
            "The scribes of Khalkedon have not yet set the type for this edition.\n"
            "The ink is not yet dry — nay, it is not yet mixed!\n"
            "The papyrus has not yet been unfurled from its sacred roll.\n\n"
            "Return when the sun has risen on the appointed day,\n"
            "and the Herald shall be ready for thine eyes.\n",
            status=425,
            content_type="text/plain; charset=utf-8",
        )

    newsletter = db.session.execute(
        db.select(Newsletter).filter_by(date=target_date)
    ).scalar_one_or_none()

    if newsletter is not None:
        return Response(
            newsletter.body,
            content_type="text/plain; charset=utf-8",
        )

    # Compose on the fly
    from herald.compose import compose_page

    last = db.session.execute(
        db.select(Newsletter).order_by(Newsletter.edition_no.desc())
    ).scalars().first()
    edition_no = (last.edition_no + 1) if last else 1

    newsletter = Newsletter(
        date=target_date,
        edition_no=edition_no,
        headline="The Khalkedon Herald",
        body="",
    )
    db.session.add(newsletter)
    db.session.flush()

    newsletter.body = compose_page(
        date=target_date, edition_no=edition_no, issue_id=newsletter.id,
    )
    db.session.commit()

    return Response(
        newsletter.body,
        content_type="text/plain; charset=utf-8",
    )


@bp.route("/submit", methods=["GET"])
def submit_form():
    return render_template("submit.html")


@bp.route("/submit", methods=["POST"])
def submit():
    is_json = request.is_json

    if is_json:
        data = request.get_json()
        body = (data.get("body") or "").strip() if data else ""
        pen_name = (data.get("pen_name") or "").strip() or None if data else None
    else:
        body = (request.form.get("body") or "").strip()
        pen_name = (request.form.get("pen_name") or "").strip() or None

    if not body or len(body) < DISPATCH_MIN_CHARS:
        error = f"Your dispatch must be at least {DISPATCH_MIN_CHARS} characters long."
        if is_json:
            return jsonify(status="error", message=error), 400
        return render_template("submit.html", error=error, body=body, pen_name=pen_name), 400

    kind = "dispatch" if len(body) <= DISPATCH_MAX_CHARS else "feature"

    submission = Submission(body=body, pen_name=pen_name, kind=kind)
    db.session.add(submission)
    db.session.commit()

    if kind == "dispatch":
        message = "Your dispatch has joined the pool and may appear in an upcoming issue."
    else:
        message = (
            "Your piece has been received as a feature candidate. "
            "Longer works may take more time to appear."
        )

    if is_json:
        return jsonify(status="ok", kind=kind, message=message)

    return render_template("submit.html", success=message)
