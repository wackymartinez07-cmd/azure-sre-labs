import json
import os
from pathlib import Path

from sandbox import storage
from src import drill


def test_selected_phase():
    values = json.loads((Path(__file__).resolve().parent.parent / 'fixtures/leader.json').read_text())
    client = storage('blob').get_blob_client('leaders', 'leader')
    steps = iter(drill.run(os.environ['LAB_PHASE']))
    if os.environ['LAB_PHASE'] == 'healthy':
        assert next(steps) == 'leader-a-locked'
        assert client.download_blob().readall() == values['initial'].encode()
        assert client.get_blob_properties().lease.state == 'leased'
    else:
        assert next(steps) == 'contender-blocked'
        assert client.download_blob().readall() == values['initial'].encode()
        assert client.get_blob_properties().lease.state == 'leased'
        assert next(steps) == 'leader-b-locked'
        assert client.download_blob().readall() == values['next'].encode()
        assert client.get_blob_properties().lease.state == 'leased'
        assert next(steps) == 'leader-b-released'
        assert client.download_blob().readall() == values['next'].encode()
        assert client.get_blob_properties().lease.state == 'available'
    assert next(steps, None) is None
