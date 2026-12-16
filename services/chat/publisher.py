"""One RabbitMQ connection per thread, reused across requests."""

import threading

import pika
from pika.exceptions import AMQPError

PROPERTIES = pika.BasicProperties(delivery_mode=2, content_type="application/json")


class Publisher:
    # BlockingConnection isn't thread-safe; FastAPI runs sync endpoints in a thread pool
    def __init__(self, parameters, exchange):
        self.parameters = parameters
        self.exchange = exchange
        self.local = threading.local()

    def connect(self):
        connection = pika.BlockingConnection(self.parameters())
        channel = connection.channel()
        channel.exchange_declare(exchange=self.exchange, exchange_type="topic", durable=True)
        self.local.connection, self.local.channel = connection, channel
        return channel

    def open_channel(self):
        connection = getattr(self.local, "connection", None)
        channel = getattr(self.local, "channel", None)
        if connection is not None and connection.is_open and channel.is_open:
            return channel
        return None

    def send(self, channel, routing_key, body):
        channel.basic_publish(exchange=self.exchange, routing_key=routing_key, body=body, properties=PROPERTIES)

    def publish(self, routing_key, body):
        channel = self.open_channel()
        if channel is None:
            self.close()
            # no retry, so a down broker costs one timeout
            self.send(self.connect(), routing_key, body)
            return
        try:
            self.send(channel, routing_key, body)
        except (AMQPError, OSError):
            # broker may have dropped an idle connection; retry once
            self.close()
            self.send(self.connect(), routing_key, body)

    def close(self):
        connection = getattr(self.local, "connection", None)
        self.local.connection = self.local.channel = None
        if connection is not None and connection.is_open:
            try:
                connection.close()
            except (AMQPError, OSError):
                pass
