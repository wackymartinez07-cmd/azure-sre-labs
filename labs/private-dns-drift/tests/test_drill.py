import json
import os
from pathlib import Path

from sandbox import AZURE, api, output
from src import drill


def test_selected_phase():
    values = json.loads((Path(__file__).resolve().parent.parent / 'fixtures/record.json').read_text())
    url = AZURE + output('zone_id') + '/A/api?api-version=2020-06-01'

    def expect(address):
        record = api('GET', url)
        assert record['properties']['TTL'] == values['ttl']
        assert record['properties']['aRecords'] == [{'ipv4Address': address}]
        assert record['etag']
        return record['etag']

    steps = iter(drill.run(os.environ['LAB_PHASE']))
    if os.environ['LAB_PHASE'] == 'healthy':
        assert next(steps) == 'record-correct'
        expect(values['correct'])
    else:
        assert next(steps) == 'drift-detected'
        drift_etag = expect(values['drift'])
        assert next(steps) == 'record-restored'
        assert expect(values['correct']) != drift_etag
    assert next(steps, None) is None
