"""Validated bulk import. Everything lands as DRAFT: import never publishes and never skips review.

Row format = the admin question payload, with `source_title` (an existing QuestionSource) instead of `source`.
All-or-nothing: if any row is invalid nothing is written. Exact duplicates are skipped and reported.
"""
import json
from types import SimpleNamespace

from django.db import transaction

from .models import Question, QuestionSource
from .serializers import AdminQuestionSerializer

MAX_ROWS = 200


def _key(exam_id, subject_id, year, stem):
    return (exam_id, subject_id, year, json.dumps(stem, sort_keys=True))


def run_import(rows, actor, dry_run=True):
    request = SimpleNamespace(user=actor)
    sources = {s.title: s.pk for s in QuestionSource.objects.all()}
    existing = {
        _key(e, s, y, stem) for e, s, y, stem in Question.objects.values_list("examination_id", "subject_id", "year", "stem")
    }
    report, prepared = [], []
    for i, row in enumerate(rows, 1):
        entry = {"row": i, "status": "valid", "errors": {}}
        report.append(entry)
        if not isinstance(row, dict):
            entry.update(status="invalid", errors={"row": "Each row must be an object."})
            continue
        data = dict(row)
        title = data.pop("source_title", None)
        if title not in sources:
            entry.update(status="invalid", errors={"source_title": "Unknown source. Create it (with rights status) first."})
            continue
        data["source"] = sources[title]
        ser = AdminQuestionSerializer(data=data, context={"request": request})
        if not ser.is_valid():
            entry.update(status="invalid", errors={k: v for k, v in ser.errors.items()})
            continue
        vd = ser.validated_data
        k = _key(vd["examination"].pk, vd["subject"].pk, vd["year"], vd["stem"])
        if k in existing:
            entry["status"] = "duplicate"
            continue
        existing.add(k)  # also catches duplicates within the same file
        prepared.append(ser)

    summary = {s: sum(1 for e in report if e["status"] == s) for s in ("valid", "invalid", "duplicate")}
    imported = 0
    if not dry_run and summary["invalid"] == 0:
        with transaction.atomic():
            for ser in prepared:
                ser.save()
                imported += 1
    return {"dry_run": dry_run, "imported": imported, **summary, "report": report}
