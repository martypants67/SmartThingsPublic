import logging
import os

from flask import Flask, abort, request
from twilio.request_validator import RequestValidator
from twilio.twiml.messaging_response import MessagingResponse

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("twilio_webhook")

app = Flask(__name__)

TWILIO_AUTH_TOKEN = os.environ["TWILIO_AUTH_TOKEN"]
validator = RequestValidator(TWILIO_AUTH_TOKEN)

STOP_KEYWORDS = {
    "stop",
    "unsubscribe",
    "opt out",
    "optout",
    "cancel",
    "end",
    "quit",
}
START_KEYWORDS = {"start", "unstop", "resubscribe"}

DEFAULT_REPLY = (
    "Thanks for your message. This WhatsApp number is monitored for review "
    "requests only and is not checked for clinical or appointment queries. "
    "For anything urgent please call 020 4614 2299 or email "
    "hello@brightfutures.health."
)
STOP_REPLY = (
    "You've been unsubscribed from Bright Futures Health WhatsApp messages. "
    "Reply START at any time to resubscribe."
)
START_REPLY = "You're resubscribed. Thank you!"


def _twiml(body: str | None) -> tuple[str, int, dict[str, str]]:
    response = MessagingResponse()
    if body:
        response.message(body)
    return str(response), 200, {"Content-Type": "text/xml"}


def remove_whatsapp_label_in_semble(phone_number: str) -> None:
    """Look up patient by phone in Semble and remove the 'whatsapp ok' label.

    TODO: implement against Semble GraphQL API.
    """
    log.info("STUB remove_whatsapp_label_in_semble for %s", phone_number)


def restore_whatsapp_label_in_semble(phone_number: str) -> None:
    """Re-apply the 'whatsapp ok' label for the given patient.

    TODO: implement against Semble GraphQL API.
    """
    log.info("STUB restore_whatsapp_label_in_semble for %s", phone_number)


@app.route("/twilio/inbound", methods=["POST"])
def inbound_whatsapp():
    signature = request.headers.get("X-Twilio-Signature", "")
    if not validator.validate(request.url, request.form, signature):
        log.warning("Rejected request with invalid Twilio signature")
        abort(403)

    from_number = request.form.get("From", "").replace("whatsapp:", "")
    body = request.form.get("Body", "").strip()
    message_sid = request.form.get("MessageSid", "")
    normalised = body.lower()

    log.info("Inbound %s from %s: %r", message_sid, from_number, body)

    if normalised in STOP_KEYWORDS:
        remove_whatsapp_label_in_semble(from_number)
        return _twiml(STOP_REPLY)

    if normalised in START_KEYWORDS:
        restore_whatsapp_label_in_semble(from_number)
        return _twiml(START_REPLY)

    return _twiml(DEFAULT_REPLY)


@app.route("/healthz", methods=["GET"])
def healthz():
    return {"status": "ok"}, 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    app.run(host="0.0.0.0", port=port)
