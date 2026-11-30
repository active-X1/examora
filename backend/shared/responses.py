from rest_framework.response import Response


def ok(data=None, meta=None, status=200):
    return Response({"data": data if data is not None else {}, "meta": meta or {}}, status=status)
