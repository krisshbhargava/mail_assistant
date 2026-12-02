import html
import json
import re
from datetime import UTC, datetime

from mail_assistant.gmail_client import get_service

METADATA_HEADERS = [
    "From",
    "To",
    "Cc",
    "Subject",
    "Date",
    "Message-ID",
    "In-Reply-To",
    "References",
    "List-Unsubscribe",
    "List-Id",
    "Precedence",
    "Auto-Submitted",
]

# Marketing emails pad their preview text with invisible characters.
_INVISIBLE_CHARS = re.compile(r"[\u00ad\u034f\u200b-\u200d\u2060\ufeff]")


def fetch_message(service, message_id: str) -> dict:
    return (
        service.users()
        .messages()
        .get(
            userId="me",
            id=message_id,
            format="metadata",
            metadataHeaders=METADATA_HEADERS,
        )
        .execute()
    )


def clean_snippet(snippet: str) -> str:
    text = html.unescape(snippet)
    text = _INVISIBLE_CHARS.sub("", text)
    return " ".join(text.split())


def parse_message(raw: dict) -> dict:
    # Header names are case-insensitive: Gmail returns both "Message-ID" and "Message-Id".
    headers = {h["name"].lower(): h["value"] for h in raw["payload"].get("headers", [])}
    return {
        "id": raw["id"],
        "thread_id": raw["threadId"],
        "internal_date": datetime.fromtimestamp(
            int(raw["internalDate"]) / 1000, tz=UTC
        ),
        "label_ids": raw.get("labelIds", []),
        "snippet": clean_snippet(raw.get("snippet", "")),
        "size_estimate": raw.get("sizeEstimate"),
        "from_header": headers.get("from"),
        "to_header": headers.get("to"),
        "cc_header": headers.get("cc"),
        "subject": headers.get("subject"),
        "date_header": headers.get("date"),
        "rfc_message_id": headers.get("message-id"),
        "in_reply_to": headers.get("in-reply-to"),
        "references_header": headers.get("references"),
        "list_unsubscribe": headers.get("list-unsubscribe"),
        "list_id": headers.get("list-id"),
        "precedence": headers.get("precedence"),
        "auto_submitted": headers.get("auto-submitted"),
    }


if __name__ == "__main__":
    service = get_service()
    listing = service.users().messages().list(userId="me", maxResults=3).execute()
    for item in listing["messages"]:
        record = parse_message(fetch_message(service, item["id"]))
        print(json.dumps(record, indent=2, default=str, ensure_ascii=False))
