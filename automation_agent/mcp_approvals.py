import threading
import time
import uuid
from contextvars import ContextVar
from math import isfinite


_approval_handler = ContextVar("mcp_approval_handler", default=None)
_pending_approvals = {}
_pending_approvals_lock = threading.Lock()


class PendingMcpApproval:
    def __init__(self, approval_id, conversation_id, display):
        self.approval_id = approval_id
        self.conversation_id = conversation_id
        self.display = display
        self.event = threading.Event()
        self.input_responses = None
        self.timeout_seconds = 300


class McpApprovalRequired(Exception):
    def __init__(self, approval_id, display):
        super().__init__(display.get("message", "MCP approval is required."))
        self.approval_id = approval_id
        self.display = display


def set_mcp_approval_handler(handler):
    return _approval_handler.set(handler)


def reset_mcp_approval_handler(token):
    _approval_handler.reset(token)


def get_mcp_approval_handler():
    return _approval_handler.get()


def _build_approval_display(server, tool_name, input_requests):
    for request_key, request in input_requests.items():
        if not isinstance(request, dict) or request.get("method") != "elicitation/create":
            continue

        params = request.get("params", {})
        if params.get("mode") != "form":
            continue

        schema = params.get("requestedSchema", params.get("requested_schema", {}))
        if not isinstance(schema, dict):
            continue

        return {
            "server": server,
            "tool": tool_name,
            "message": params.get(
                "message",
                f"{server} requests approval for this action."
            ),
            "requestKey": request_key,
            "schema": schema
        }

    return None


def request_mcp_approval(
    server,
    tool_name,
    input_requests,
    conversation_id,
    on_progress,
    cancel_event=None,
    timeout_seconds=300,
    approval_id=None,
    resume_response=None
):
    display = _build_approval_display(server, tool_name, input_requests)
    if display is None:
        return None

    request_key = display["requestKey"]
    if resume_response is not None:
        if resume_response.get("action") not in {"accept", "decline", "cancel"}:
            resume_response = {"action": "cancel", "content": {}}
        if resume_response.get("action") == "accept" and not validate_mcp_approval_content(
            display,
            resume_response.get("content", {}),
        ):
            resume_response = {"action": "cancel", "content": {}}
        return {request_key: resume_response}

    if conversation_id is None or on_progress is None:
        return {request_key: {"action": "cancel"}}

    raise McpApprovalRequired(
        approval_id or uuid.uuid4().hex,
        display
    )


def register_pending_mcp_approval(
    approval_id,
    conversation_id,
    display,
    timeout_seconds=300
):
    with _pending_approvals_lock:
        pending = _pending_approvals.get(approval_id)
        if pending is None:
            pending = PendingMcpApproval(
                approval_id,
                conversation_id,
                display
            )
            pending.timeout_seconds = timeout_seconds
            _pending_approvals[approval_id] = pending
        elif pending.conversation_id != conversation_id:
            raise ValueError("Approval ID is already bound to another conversation.")
        return pending


def wait_for_mcp_approval(approval_id, cancel_event=None, timeout_seconds=300):
    with _pending_approvals_lock:
        pending = _pending_approvals.get(approval_id)

    if pending is None:
        return None

    deadline = time.monotonic() + min(
        timeout_seconds,
        getattr(pending, "timeout_seconds", timeout_seconds)
    )
    while time.monotonic() < deadline:
        if pending.event.wait(0.25):
            break
        if cancel_event is not None and cancel_event.is_set():
            break

    with _pending_approvals_lock:
        _pending_approvals.pop(approval_id, None)

    response = pending.input_responses
    if response is not None:
        return response.get(pending.display["requestKey"])

    return {"action": "cancel", "content": {}}


def clear_pending_mcp_approval(approval_id):
    with _pending_approvals_lock:
        _pending_approvals.pop(approval_id, None)


def validate_mcp_approval_content(display, content):
    if not isinstance(content, dict):
        return False

    schema = display.get("schema", {})
    properties = schema.get("properties", {})
    required = schema.get("required", [])

    if any(name not in properties for name in content):
        return False

    for name in required:
        if name not in content or content[name] is None or content[name] == "":
            return False

    for name, value in content.items():
        definition = properties[name]
        expected_type = definition.get("type")

        if "enum" in definition and value not in definition["enum"]:
            return False
        if expected_type == "boolean" and not isinstance(value, bool):
            return False
        if expected_type == "string" and not isinstance(value, str):
            return False
        if expected_type in {"number", "integer"}:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return False
            if not isfinite(value):
                return False
            if expected_type == "integer" and not isinstance(value, int):
                return False

    return True


def resolve_mcp_approval(conversation_id, approval_id, action, content=None):
    if action not in {"accept", "decline", "cancel"}:
        return False

    with _pending_approvals_lock:
        pending = _pending_approvals.get(approval_id)
        if pending is None or pending.conversation_id != conversation_id:
            return False

        content = content or {}
        if action == "accept" and not validate_mcp_approval_content(
            pending.display,
            content
        ):
            return False

        response = {"action": action}
        if action == "accept":
            response["content"] = content

        pending.input_responses = {
            pending.display["requestKey"]: response
        }
        pending.event.set()
        return True


def get_pending_mcp_approvals(conversation_id):
    with _pending_approvals_lock:
        return [
            {"id": pending.approval_id, **pending.display}
            for pending in _pending_approvals.values()
            if pending.conversation_id == conversation_id
            and pending.input_responses is None
        ]