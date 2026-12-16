import json
import os
from pathlib import Path

from sandbox import storage
from src import drill


def test_selected_phase():
    values = json.loads((Path(__file__).resolve().parent.parent / 'fixtures/slot.json').read_text())
    client = storage('table').get_table_client('Maintenance')
    steps = iter(drill.run(os.environ['LAB_PHASE']))
    if os.environ['LAB_PHASE'] == 'healthy':
        assert next(steps) == 'slot-free'
        assert client.get_entity(values['partition'], values['row'])['owner'] == ''
    else:
        assert next(steps) == 'one-claim-won'
        claimed = client.get_entity(values['partition'], values['row'])
        assert claimed['owner'] in values['owners'][:2]
        assert next(steps) == 'slot-released'
        assert client.get_entity(values['partition'], values['row'])['owner'] == ''
        assert next(steps) == 'new-claim-won'
        assert client.get_entity(values['partition'], values['row'])['owner'] == values['owners'][2]
    assert next(steps, None) is None
