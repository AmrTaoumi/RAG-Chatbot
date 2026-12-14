# RabbitMQ crash recovery

## Problem

RabbitMQ had no restart policy and no volume. After a crash it stayed down, and recreating the container deleted every queued message. Ingestion skips URLs it has already seen, so a lost `DocumentDiscovered` or `DocumentFetched` meant that PDF was never indexed.

## Fix (`docker-compose.yml`)

- `restart: unless-stopped`: Docker restarts RabbitMQ after a crash.
- `volumes: rabbitmq_data:/var/lib/rabbitmq`: durable queues and persistent messages are kept outside the container.
- `hostname: rabbitmq`: RabbitMQ stores its data under `rabbit@<hostname>`. The default hostname is the container ID, so without a fixed name a recreated container would not find the old data.

Our queues are declared durable and events are published with `delivery_mode=2`, so they are written to the volume. Consumers ack only after their work is saved, so a message being processed during a crash is delivered again.

## Tests (run on 14 Dec 2026)

| Test | Before | After |
|---|---|---|
| A: persistent message, container deleted and recreated | not tested (no volume, so the queue is lost) | message kept (`messages after: 1`) |
| B: `rabbitmqctl stop` inside the container | not tested (no restart policy, so it stays exited) | restarted by Docker (`running restarts=1`) |

The fix was already applied when the tests ran, so there is no "before" output. The node name `rabbit@rabbitmq` confirms the fixed hostname was active.

### Test A: container deleted and recreated

```
$ c -X PUT $API/queues/%2F/persist-test -d '{"durable":true}' -w '%{http_code}\n'
201
$ c -X POST $API/exchanges/%2F/amq.default/publish -d '{"properties":{"delivery_mode":2},"routing_key":"persist-test","payload":"hello","payload_encoding":"string"}'
{"routed":true}
messages before: 1

$ docker compose ps -q rabbitmq
1c52f1c0948bf96d3a74bbb2b40001569b3fbccc57caef0fe5e651de1f2120d5
$ docker compose rm -sf rabbitmq
 ✔ Container rag-chatbot-rabbitmq-1 Removed
$ docker compose up -d --wait rabbitmq
 ✔ Container rag-chatbot-rabbitmq-1 Healthy
$ docker compose ps -q rabbitmq
cbf5010c53e71f43640e36fccde6ab6f3ef8b13ff18b13cf55f1f064e1ccf5c8

messages after: 1
```

### Test B: RabbitMQ stopped inside the container

```
$ docker compose exec rabbitmq rabbitmqctl stop
Stopping and halting node rabbit@rabbitmq ...
$ sleep 20
$ docker inspect -f '{{.State.Status}} restarts={{.RestartCount}}' rag-chatbot-rabbitmq-1
running restarts=1

$ docker inspect -f 'hostname={{.Config.Hostname}} restart={{.HostConfig.RestartPolicy.Name}}' rag-chatbot-rabbitmq-1
hostname=rabbitmq restart=unless-stopped
```