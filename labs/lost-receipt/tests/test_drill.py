import json
import os
from pathlib import Path

from sandbox import WORK, storage
from src import drill


def test_selected_phase():
    values = json.loads((Path(__file__).resolve().parent.parent / 'fixtures/message.json').read_text())
    client = storage('queue').get_queue_client('repairs')
    steps = iter(drill.run(os.environ['LAB_PHASE']))
    if os.environ['LAB_PHASE'] == 'healthy':
        assert next(steps) == 'message-visible'
        messages = client.peek_messages(max_messages=1)
        assert len(messages) == 1 and messages[0].id == (WORK / 'message-id').read_text()
        assert messages[0].content == values['before'] and messages[0].dequeue_count == 0
    else:
        assert next(steps) == 'stale-receipt-rejected'
        assert not client.peek_messages(max_messages=1)
        assert next(steps) == 'updated-message-visible'
        messages = client.peek_messages(max_messages=1)
        assert len(messages) == 1 and messages[0].id == (WORK / 'message-id').read_text()
        assert messages[0].content == values['after'] and messages[0].dequeue_count == 1
        assert next(steps) == 'message-redelivered'
        messages = client.peek_messages(max_messages=1)
        assert len(messages) == 1 and messages[0].id == (WORK / 'message-id').read_text()
        assert messages[0].content == values['after'] and messages[0].dequeue_count > 1
        assert next(steps) == 'queue-empty'
        assert client.receive_message(visibility_timeout=60) is None
    assert next(steps, None) is None
