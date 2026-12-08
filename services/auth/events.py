import json
import logging
import os
import uuid
from datetime import datetime, timezone

import pika

logger = logging.getLogger(__name__)

EXCHANGE = "rag.topic"

USER_LOGGED_IN = "UserLoggedIn"
USER_LOGGED_OUT = "UserLoggedOut"

ROUTING_KEYS = {
    USER_LOGGED_IN: "user.logged_in",
    USER_LOGGED_OUT: "user.logged_out",
}

# keep these short so a slow broker cant hold up login or logout
SOCKET_TIMEOUT = 2
STACK_TIMEOUT = 3
BLOCKED_CONNECTION_TIMEOUT = 2


def connection_parameters(url):
    params = pika.URLParameters(url)
    params.socket_timeout = SOCKET_TIMEOUT
    params.stack_timeout = STACK_TIMEOUT
    params.blocked_connection_timeout = BLOCKED_CONNECTION_TIMEOUT
    return params


def user_event(event_type, user_id):
    # user id only
    return {
        "eventType": event_type,
        "eventId": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "correlationId": str(uuid.uuid4()),
        "payload": {"user_id": user_id},
    }


def publish_user_event(event_type, user_id):
    event = user_event(event_type, user_id)
    # a broker problem must not fail the login or logout
    try:
        connection = pika.BlockingConnection(connection_parameters(os.environ["RABBITMQ_URL"]))
        try:
            channel = connection.channel()
            channel.exchange_declare(exchange=EXCHANGE, exchange_type="topic", durable=True)
            channel.basic_publish(
                exchange=EXCHANGE,
                routing_key=ROUTING_KEYS[event_type],
                body=json.dumps(event),
                properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"),
            )
        finally:
            connection.close()
    except Exception as e:
        # %r because some pika errors have an empty message
        logger.warning(
            "could not publish %s correlationId=%s error=%r", event_type, event["correlationId"], e
        )
