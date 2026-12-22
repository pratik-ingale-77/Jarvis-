
"""
WhatsApp Web automation for JARVIS.

- Opens WhatsApp Web in a separate Chrome profile.
- Allows QR-code login.
- Searches for a saved contact.
- Prepares a message without sending it.
- Sends only after explicit confirmation.
"""

import re
from pathlib import Path

from playwright.sync_api import (
    TimeoutError as PlaywrightTimeoutError,
    sync_playwright,
)

WHATSAPP_URL = "https://web.whatsapp.com/"
PROFILE_DIR = Path(__file__).resolve().parent / "whatsapp_chrome_profile"

_playwright = None
_context = None
_page = None

_pending_message = None
_pending_contact = None


def _is_page_ready(page):
    """Check whether the WhatsApp chat list is available."""
    try:
        page.locator("#pane-side").wait_for(
            state="visible",
            timeout=2500
        )
        return True
    except PlaywrightTimeoutError:
        return False


def open_whatsapp():
    """Open WhatsApp Web in a persistent Chrome profile."""
    global _playwright, _context, _page

    try:
        if _page is not None and not _page.is_closed():
            _page.bring_to_front()
            return "WhatsApp Web is already open."

        PROFILE_DIR.mkdir(parents=True, exist_ok=True)

        _playwright = sync_playwright().start()

        _context = _playwright.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            channel="chrome",
            headless=False,
            viewport={"width": 1280, "height": 900},
            args=["--start-maximized"],
        )

        _page = (
            _context.pages[0]
            if _context.pages
            else _context.new_page()
        )

        _page.goto(
            WHATSAPP_URL,
            wait_until="domcontentloaded",
            timeout=60000
        )

        _page.bring_to_front()

        if _is_page_ready(_page):
            return "WhatsApp Web is ready."

        return (
            "WhatsApp Web is open. Please scan the QR code "
            "using your phone. Wait until your chats appear."
        )

    except Exception as exc:
        close_whatsapp()
        return f"Could not open WhatsApp Web: {exc}"


def _find_search_box(page):
    """Find the WhatsApp contact search box."""

    selectors = [
        'div[contenteditable="true"][data-tab="3"]',
        'div[contenteditable="true"][data-tab="2"]',
        'div[contenteditable="true"][data-testid="chat-list-search"]',
        'div[role="textbox"][contenteditable="true"]',
    ]

    for selector in selectors:
        locator = page.locator(selector).first

        try:
            locator.wait_for(
                state="visible",
                timeout=2000
            )

            label = (
                locator.get_attribute("aria-label") or ""
            ).lower()

            placeholder = (
                locator.get_attribute("data-placeholder") or ""
            ).lower()

            if (
                "search" in label
                or "search" in placeholder
                or "data-tab" in selector
                or "chat-list-search" in selector
            ):
                return locator

        except PlaywrightTimeoutError:
            continue

    raise RuntimeError(
        "Could not find WhatsApp search box. "
        "Make sure you are logged in."
    )


def _find_message_box(page):
    """Find the message composer."""

    selectors = [
        'footer div[contenteditable="true"][data-tab]',
        'footer div[role="textbox"][contenteditable="true"]',
        'div[contenteditable="true"][data-tab="10"]',
        'footer div[contenteditable="true"]',
    ]

    for selector in selectors:
        locator = page.locator(selector).last

        try:
            locator.wait_for(
                state="visible",
                timeout=2500
            )
            return locator

        except PlaywrightTimeoutError:
            continue

    raise RuntimeError(
        "Could not find WhatsApp message box."
    )


def parse_message_request(command):
    """
    Understand commands such as:
    send a whatsapp message to Rahul saying hello
    message Rahul saying hello
    text Rahul saying hello
    """

    if not command:
        return None

    command = command.strip()

    patterns = [
        r"^(?:send\s+)?(?:a\s+)?(?:whatsapp\s+)?message\s+to\s+(.+?)\s+saying\s+(.+)$",
        r"^(?:send\s+)?(?:a\s+)?message\s+(.+?)\s+saying\s+(.+)$",
        r"^message\s+(.+?)\s+saying\s+(.+)$",
        r"^text\s+(.+?)\s+saying\s+(.+)$",
        r"^send\s+whatsapp\s+to\s+(.+?)\s+saying\s+(.+)$",
    ]

    for pattern in patterns:
        match = re.match(
            pattern,
            command,
            flags=re.IGNORECASE
        )

        if match:
            contact = match.group(1).strip(" .,!?")
            message = match.group(2).strip()

            if contact and message:
                return contact, message

    return None


def prepare_message(contact, message):
    """Prepare a WhatsApp message without sending it."""

    global _pending_message
    global _pending_contact
    global _page

    if not contact or not message:
        return "I need a contact name and a message."

    if _page is None or _page.is_closed():
        result = open_whatsapp()

        if _page is None or _page.is_closed():
            return result

    try:
        _page.bring_to_front()

        if not _is_page_ready(_page):
            return (
                "WhatsApp is not logged in. "
                "Please scan the QR code and wait for your chats."
            )

        search_box = _find_search_box(_page)

        search_box.click()
        search_box.fill(contact)

        _page.wait_for_timeout(1200)

        chat_list = _page.locator("#pane-side")

        try:
            chat_list.get_by_text(
                contact,
                exact=True
            ).first.click(timeout=3500)

        except Exception:
            result = chat_list.locator(
                '[role="listitem"], '
                '[data-testid="cell-frame-container"]'
            ).filter(
                has_text=contact
            ).first

            result.click(timeout=5000)

        _page.wait_for_timeout(900)

        header_text = _page.locator(
            "header"
        ).last.inner_text(timeout=4000)

        if contact.casefold() not in header_text.casefold():
            return (
                f"I could not verify the contact {contact}. "
                "Nothing has been sent."
            )

        composer = _find_message_box(_page)

        composer.click()
        composer.fill(message)

        _pending_contact = contact
        _pending_message = message

        return (
            f"Message prepared for {contact}: {message}. "
            "The message has NOT been sent. "
            "Say confirm to send or cancel to discard."
        )

    except Exception as exc:
        _pending_message = None
        _pending_contact = None

        return f"Could not prepare WhatsApp message: {exc}"


def has_pending_message():
    """Check whether a message is waiting for confirmation."""

    return (
        _pending_message is not None
        and _pending_contact is not None
    )


def confirm_pending_message():
    """Send the prepared message after confirmation."""

    global _pending_message
    global _pending_contact

    if not has_pending_message():
        return "There is no pending WhatsApp message."

    try:
        if _page is None or _page.is_closed():
            return "WhatsApp is not open. Message was not sent."

        composer = _find_message_box(_page)

        current_text = composer.inner_text().strip()

        if current_text != _pending_message.strip():
            return (
                "The message has changed. "
                "I did not send it. Please prepare it again."
            )

        contact = _pending_contact

        composer.press("Enter")

        _page.wait_for_timeout(1200)

        _pending_message = None
        _pending_contact = None

        return (
            f"Your WhatsApp message to {contact} "
            "has been submitted."
        )

    except Exception as exc:
        return (
            "Could not confirm that the WhatsApp message "
            f"was sent: {exc}"
        )


def cancel_pending_message():
    """Cancel a prepared message without sending it."""

    global _pending_message
    global _pending_contact

    if not has_pending_message():
        return "There is no pending WhatsApp message."

    contact = _pending_contact

    try:
        if _page is not None and not _page.is_closed():
            composer = _find_message_box(_page)
            composer.fill("")

    except Exception:
        pass

    _pending_message = None
    _pending_contact = None

    return (
        f"Message to {contact} cancelled. "
        "Nothing was sent."
    )


def close_whatsapp():
    """Close WhatsApp browser session."""

    global _playwright
    global _context
    global _page

    try:
        if _context is not None:
            _context.close()

    except Exception:
        pass

    try:
        if _playwright is not None:
            _playwright.stop()

    except Exception:
        pass

    _page = None
    _context = None
    _playwright = None
