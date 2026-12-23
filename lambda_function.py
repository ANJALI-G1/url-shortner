import base64
import json
import os
import secrets
import string
import time
from urllib.parse import urlparse

import boto3
from botocore.exceptions import ClientError

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
ALPHABET = string.ascii_letters + string.digits


def reply(status, body=None, headers=None):
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json", **(headers or {})},
        "body": json.dumps(body or {}),
    }


def create(event):
    try:
        raw = event.get("body") or "{}"
        if event.get("isBase64Encoded"):
            raw = base64.b64decode(raw).decode()
        data = json.loads(raw)
        url = data["url"]
        days = int(data.get("days", 30))
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError
        if len(url) > 2048 or not 1 <= days <= 365:
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError):
        return reply(400, {"error": "send a valid http(s) url; days must be 1-365"})

    now = int(time.time())
    for _ in range(3):
        code = "".join(secrets.choice(ALPHABET) for _ in range(7))
        try:
            table.put_item(
                Item={"code": code, "longUrl": url, "createdAt": now,
                      "expiresAt": now + days * 86400},
                ConditionExpression="attribute_not_exists(code)",
            )
        except ClientError as e:
            if e.response["Error"]["Code"] != "ConditionalCheckFailedException":
                raise
            continue
        domain = event["requestContext"]["domainName"]
        return reply(201, {"code": code, "shortUrl": f"https://{domain}/{code}"})
    return reply(503, {"error": "could not generate a code, retry"})


def redirect(event):
    code = event["pathParameters"]["code"]
    item = table.get_item(Key={"code": code}).get("Item")
    # TTL deletion can lag, so check expiry here too
    if not item or item["expiresAt"] <= time.time():
        return reply(404, {"error": "not found"})
    return reply(302, headers={"location": item["longUrl"]})


def lambda_handler(event, context):
    route = event.get("routeKey")
    if route == "POST /links":
        return create(event)
    if route == "GET /{code}":
        return redirect(event)
    return reply(404, {"error": "unknown route"})
