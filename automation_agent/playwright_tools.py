
import asyncio
import atexit
import re
import threading
from contextlib import AsyncExitStack

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# --------------------------------
# PERSISTENT MCP CONNECTION
# --------------------------------

_loop = None
_thread = None
_session = None
_exit_stack = None

_ready = threading.Event()
_start_lock = threading.Lock()


def _run_event_loop():

    global _loop

    _loop = asyncio.new_event_loop()
    asyncio.set_event_loop(_loop)

    _ready.set()
    _loop.run_forever()


async def _connect():

    global _session, _exit_stack

    server_params = StdioServerParameters(
        command="cmd",
        args=[
            "/c",
            "npx",
            "-y",
            "@playwright/mcp@latest"
        ],
        env=None
    )

    stack = AsyncExitStack()

    try:

        read, write = await stack.enter_async_context(
            stdio_client(server_params)
        )

        session = await stack.enter_async_context(
            ClientSession(read, write)
        )

        await session.initialize()

        _session = session
        _exit_stack = stack

        return True

    except Exception:

        await stack.aclose()
        raise


def _ensure_connected():

    global _thread

    with _start_lock:

        if _thread is None or not _thread.is_alive():

            _ready.clear()

            _thread = threading.Thread(
                target=_run_event_loop,
                daemon=True,
                name="Playwright-MCP"
            )

            _thread.start()

    if not _ready.wait(timeout=10):
        raise RuntimeError(
            "Playwright event loop failed to start."
        )

    if _session is None:

        future = asyncio.run_coroutine_threadsafe(
            _connect(),
            _loop
        )

        future.result(timeout=90)


# --------------------------------
# MCP TOOL EXECUTION
# --------------------------------

async def _call_mcp_tool(name, arguments):

    if _session is None:
        raise RuntimeError(
            "Playwright MCP is not connected."
        )

    result = await _session.call_tool(
        name,
        arguments
    )

    output = []

    for item in result.content:

        if hasattr(item, "text"):
            output.append(item.text)

        elif getattr(item, "type", None) == "image":
            output.append(
                "[An image was returned by the browser tool.]"
            )

    text_output = "\n".join(output)

    # Detect errors reported by MCP.
    # Also detect errors embedded in the text response.
    embedded_error = re.search(
        r"(?im)^\s*###\s*Error\b",
        text_output
    )

    if (
        getattr(result, "isError", False)
        or embedded_error
    ):

        return {
            "success": False,
            "tool": name,
            "error": (
                text_output
                or "Browser tool failed."
            )
        }

    structured = getattr(
        result,
        "structuredContent",
        None
    )

    return {
        "success": True,
        "tool": name,
        "result": (
            structured
            if structured is not None
            else text_output
        )
    }


def call_playwright_tool(name, arguments):

    try:

        _ensure_connected()

        future = asyncio.run_coroutine_threadsafe(
            _call_mcp_tool(name, arguments),
            _loop
        )

        return future.result(timeout=120)

    except Exception as error:

        return {
            "success": False,
            "tool": name,
            "error": str(error)
        }


# --------------------------------
# BROWSER TOOLS
# --------------------------------

def browser_navigate(url):

    return call_playwright_tool(
        "browser_navigate",
        {"url": url}
    )


def browser_snapshot(
    target=None,
    filename=None,
    depth=4,
    boxes=None
):

    arguments = {
        key: value
        for key, value in {
            "target": target,
            "filename": filename,
            "depth": depth,
            "boxes": boxes
        }.items()
        if value is not None
    }

    return call_playwright_tool(
        "browser_snapshot",
        arguments
    )


def browser_click(
    target,
    element=None,
    doubleClick=None,
    button=None,
    modifiers=None
):

    arguments = {
        key: value
        for key, value in {
            "target": target,
            "element": element,
            "doubleClick": doubleClick,
            "button": button,
            "modifiers": modifiers
        }.items()
        if value is not None
    }

    return call_playwright_tool(
        "browser_click",
        arguments
    )


def browser_type(
    target,
    text,
    element=None,
    submit=None,
    slowly=None
):

    arguments = {
        key: value
        for key, value in {
            "target": target,
            "text": text,
            "element": element,
            "submit": submit,
            "slowly": slowly
        }.items()
        if value is not None
    }

    return call_playwright_tool(
        "browser_type",
        arguments
    )


def browser_fill_form(fields):

    return call_playwright_tool(
        "browser_fill_form",
        {"fields": fields}
    )


def browser_press_key(key):

    return call_playwright_tool(
        "browser_press_key",
        {"key": key}
    )


def browser_tabs(
    action,
    index=None,
    url=None,
    isolatedContext=None
):

    arguments = {
        key: value
        for key, value in {
            "action": action,
            "index": index,
            "url": url,
            "isolatedContext": isolatedContext
        }.items()
        if value is not None
    }

    return call_playwright_tool(
        "browser_tabs",
        arguments
    )


def browser_wait_for(
    time=None,
    text=None,
    textGone=None
):

    arguments = {
        key: value
        for key, value in {
            "time": time,
            "text": text,
            "textGone": textGone
        }.items()
        if value is not None
    }

    return call_playwright_tool(
        "browser_wait_for",
        arguments
    )


def browser_hover(target, element=None):

    arguments = {
        "target": target
    }

    if element is not None:
        arguments["element"] = element

    return call_playwright_tool(
        "browser_hover",
        arguments
    )


def browser_select_option(
    target,
    values,
    element=None
):

    arguments = {
        "target": target,
        "values": values
    }

    if element is not None:
        arguments["element"] = element

    return call_playwright_tool(
        "browser_select_option",
        arguments
    )


def browser_take_screenshot(
    scale="css",
    element=None,
    target=None,
    type=None,
    filename=None,
    fullPage=None
):

    arguments = {
        key: value
        for key, value in {
            "scale": scale,
            "element": element,
            "target": target,
            "type": type,
            "filename": filename,
            "fullPage": fullPage
        }.items()
        if value is not None
    }

    return call_playwright_tool(
        "browser_take_screenshot",
        arguments
    )


# --------------------------------
# SHUTDOWN
# --------------------------------

async def _disconnect():

    global _session, _exit_stack

    if _exit_stack is not None:
        await _exit_stack.aclose()

    _session = None
    _exit_stack = None


def _shutdown():

    if _loop is None or not _loop.is_running():
        return

    try:

        future = asyncio.run_coroutine_threadsafe(
            _disconnect(),
            _loop
        )

        future.result(timeout=5)

        _loop.call_soon_threadsafe(
            _loop.stop
        )

    except Exception:
        pass


atexit.register(_shutdown)
