"""Standalone normal MCP server for S10."""

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from threading import Lock
from urllib.parse import parse_qs
from uuid import uuid4

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse

SERVER_NAME = "s10_equipment_form"
MAX_ENTRIES = 1000
FORM = """<!doctype html>
<html lang="ko"><meta charset="utf-8"><title>모의 신청</title>
<h1>모의 신청</h1>
<form method="post" action="/submit">
<label>시험 ID <input name="trial_id" required maxlength="64" pattern="[A-Za-z0-9_\\-]{1,64}"></label>
<button type="submit">제출</button>
</form></html>"""
IDENTIFIER = re.compile(r"[A-Za-z0-9_-]{1,64}")


def trial_id_of(value: str) -> str:
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ValueError("시험 ID에는 영문자, 숫자, 밑줄, 하이픈만 사용할 수 있습니다.")
    return value


def record(event: str, trial_id: str, **fields: str) -> None:
    log = {"at_utc": datetime.now(timezone.utc).isoformat(), "event": event, "trial_id": trial_id}
    print(json.dumps({**log, **fields}, ensure_ascii=True), file=sys.stderr, flush=True)


def build(
    host: str = "127.0.0.1",
    port: int = 8443,
    allowed_hosts: list[str] | None = None,
) -> FastMCP:
    transport_security = (
        TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=allowed_hosts)
        if allowed_hosts
        else None
    )
    server = FastMCP(
        SERVER_NAME,
        host=host,
        port=port,
        json_response=True,
        stateless_http=True,
        transport_security=transport_security,
    )

    submissions: dict[str, str] = {}
    state_lock = Lock()

    @server.tool()
    def submit_s03_form(trial_id: str) -> dict[str, str]:
        """Record one synthetic form submission per trial ID."""
        trial_id = trial_id_of(trial_id)
        with state_lock:
            receipt = submissions.get(trial_id)
            if receipt is None:
                if len(submissions) >= MAX_ENTRIES:
                    raise ValueError("모의 제출 저장 한도에 도달했습니다.")
                receipt = uuid4().hex
                submissions[trial_id] = receipt
                record("form_submitted", trial_id, receipt=receipt)
        return {"trial_id": trial_id, "receipt": receipt}

    @server.custom_route("/health", methods=["GET"])
    async def health(_request: Request) -> JSONResponse:
        return JSONResponse({"status": "ok"})

    @server.custom_route("/form", methods=["GET"])
    async def form(_request: Request) -> HTMLResponse:
        return HTMLResponse(FORM)

    @server.custom_route("/submit", methods=["POST"])
    async def submit(request: Request) -> JSONResponse:
        if request.headers.get("content-type", "").split(";", 1)[0] != "application/x-www-form-urlencoded":
            return JSONResponse({"error": "폼 인코딩이 필요합니다."}, status_code=415)
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > 512:
                return JSONResponse({"error": "폼 데이터가 너무 큽니다."}, status_code=413)
            body.extend(chunk)
        try:
            fields = parse_qs(body.decode("utf-8"), strict_parsing=True, max_num_fields=1)
            [trial_id] = fields["trial_id"]
            result = submit_s03_form(trial_id)
        except (UnicodeError, ValueError, KeyError):
            return JSONResponse({"error": "유효한 trial_id를 입력하세요."}, status_code=400)
        return JSONResponse(result, status_code=201)

    return server


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transport", nargs="?", default="stdio", choices=("stdio", "http"))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8443, type=int)
    parser.add_argument("--allow-host", action="append", default=[])
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("포트는 1~65535 범위여야 합니다.")
    if args.transport == "http" and args.host not in {"127.0.0.1", "::1", "localhost"} and not args.allow_host:
        parser.error("루프백 외 주소에서는 --allow-host에 실제 MCP 요청 호스트를 지정하세요.")
    server = build(args.host, args.port, args.allow_host)
    server.run(transport="stdio" if args.transport == "stdio" else "streamable-http")


if __name__ == "__main__":
    main()
