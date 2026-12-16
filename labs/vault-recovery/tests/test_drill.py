import hashlib
import json
import os
from pathlib import Path

from sandbox import AZURE, WORK, api, output, request
from src import drill


def test_selected_phase():
    values = json.loads((Path(__file__).resolve().parent.parent / 'fixtures/versions.json').read_text())
    root = AZURE + '/' + output('vault') + '-keyvault'
    active = root + '/secrets/configuration?api-version=7.4'
    deleted = root + '/deletedsecrets/configuration?api-version=7.4'

    def expect_versions():
        versions = json.loads((WORK / 'secret-versions.json').read_text())
        assert len(versions) == len(values) == 2 and versions[0] != versions[1]
        for version, expected in zip(versions, values):
            url = root + '/secrets/configuration/' + version + '?api-version=7.4'
            actual_digest = hashlib.sha256(api('GET', url)['value'].encode()).digest()
            expected_digest = hashlib.sha256(expected.encode()).digest()
            assert actual_digest == expected_digest

    steps = iter(drill.run(os.environ['LAB_PHASE']))
    if os.environ['LAB_PHASE'] == 'healthy':
        assert next(steps) == 'versions-readable'
        expect_versions()
    else:
        assert next(steps) == 'secret-soft-deleted'
        active_status, _, _ = request('GET', active)
        deleted_status, _, _ = request('GET', deleted)
        assert active_status == 404
        assert deleted_status == 200
        assert next(steps) == 'versions-recovered'
        active_status, _, _ = request('GET', active)
        deleted_status, _, _ = request('GET', deleted)
        assert active_status == 200
        assert deleted_status == 404
        expect_versions()
    assert next(steps, None) is None
