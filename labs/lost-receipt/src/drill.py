import json
import sys
from pathlib import Path

from azure.core.exceptions import HttpResponseError, ResourceNotFoundError

from sandbox import WORK, check, poll, storage

FIXTURE = Path(__file__).resolve().parent.parent / 'fixtures/message.json'
QUEUE = 'repairs'
MESSAGE_ID = WORK / 'message-id'


def queue():
    return storage('queue').get_queue_client(QUEUE)


def run(phase):
    values = json.loads(FIXTURE.read_text())
    client = queue()
    if phase == 'healthy':
        client.create_queue()
        sent = client.send_message(values['before'])
        MESSAGE_ID.write_text(sent.id)
        peeked = client.peek_messages(max_messages=1)
        check(len(peeked) == 1 and peeked[0].id == sent.id and peeked[0].content == values['before'],
              'peek did not return the enqueued message')
        yield 'message-visible'
    elif phase == 'incident':
        first = client.receive_message(visibility_timeout=60)
        check(first is not None and first.id == MESSAGE_ID.read_text(), 'message missing on first receive')
        check(first.content == values['before'] and first.dequeue_count == 1, 'unexpected first delivery')
        updated = client.update_message(first.id, first.pop_receipt, content=values['after'], visibility_timeout=60)
        check(updated.pop_receipt and updated.pop_receipt != first.pop_receipt, 'receipt did not rotate')
        try:
            client.delete_message(first.id, first.pop_receipt)
        except HttpResponseError as exc:
            check(exc.status_code == 400 and exc.error_code == 'PopReceiptMismatch',
                  'old receipt failed for an unexpected reason')
        else:
            raise AssertionError('old receipt deleted the message')
        yield 'stale-receipt-rejected'
        released = client.update_message(first.id, updated.pop_receipt, visibility_timeout=0)
        check(released.pop_receipt and released.pop_receipt != updated.pop_receipt, 'release receipt did not rotate')
        visible = poll(lambda: client.peek_messages(max_messages=1))
        check(visible[0].id == first.id and visible[0].content == values['after'], 'updated message was lost')
        yield 'updated-message-visible'
        second = client.receive_message(visibility_timeout=60)
        check(second is not None and second.id == first.id and second.content == values['after'],
              'redelivery did not retain the message')
        check(second.dequeue_count > first.dequeue_count and second.pop_receipt != released.pop_receipt,
              'redelivery did not advance count and receipt')
        latest = client.update_message(second.id, second.pop_receipt, visibility_timeout=0)
        check(latest.pop_receipt and latest.pop_receipt != second.pop_receipt, 'receipt did not rotate')
        poll(lambda: client.peek_messages(max_messages=1))
        yield 'message-redelivered'
        client.delete_message(second.id, latest.pop_receipt)
        check(not client.peek_messages(max_messages=1), 'queue is not empty')
        yield 'queue-empty'
    else:
        raise ValueError('expected healthy or incident')


def cleanup():
    if not (WORK / 'arm-verified').exists():
        return
    client = queue()
    try:
        client.delete_queue()
    except ResourceNotFoundError:
        return
    try:
        client.get_queue_properties()
    except ResourceNotFoundError:
        return
    raise AssertionError('queue still exists')


if __name__ == '__main__':
    for step in run(sys.argv[1]):
        print(step, flush=True)
