import json
import os
import re
import sys
from pathlib import Path

from sandbox import AZURE, api, check, output, request

FIXTURE = Path(__file__).resolve().parent.parent / 'fixtures/record.json'


def record_url():
    group = output('group_id')
    zone = output('zone_id')
    check(re.fullmatch(r'/subscriptions/[a-f0-9-]{36}/resourcegroups/rg-[a-z0-9]+', group, re.I)
          and group.lower().endswith(os.environ['LAB_RUN']), 'foreign resource group')
    check(zone.lower() == (group + '/providers/Microsoft.Network/privateDnsZones/svc.internal').lower(),
          'unexpected private DNS zone')
    return AZURE + zone + '/A/api?api-version=2020-06-01'


def payload(address, ttl):
    return {'properties': {'TTL': ttl, 'aRecords': [{'ipv4Address': address}]}}


def read_record():
    return api('GET', record_url())


def run(phase):
    values = json.loads(FIXTURE.read_text())
    url = record_url()
    if phase == 'healthy':
        api('PUT', url, payload(values['correct'], values['ttl']), headers={'If-None-Match': '*'})
        yield 'record-correct'
    elif phase == 'incident':
        before = read_record()
        old_etag = before['etag']
        api('PUT', url, payload(values['drift'], values['ttl']), headers={'If-Match': old_etag})
        drifted = read_record()
        check(drifted['properties']['aRecords'] == [{'ipv4Address': values['drift']}], 'drift not visible')
        check(drifted['etag'] != old_etag, 'drift did not change ETag')
        status, _, _ = request('PUT', url, payload(values['correct'], values['ttl']), headers={'If-Match': old_etag})
        check(status == 412, f'stale correction returned HTTP {status}, not 412')
        check(read_record()['etag'] == drifted['etag'], 'stale correction changed record')
        yield 'drift-detected'
        current = read_record()
        api('PUT', url, payload(values['correct'], values['ttl']), headers={'If-Match': current['etag']})
        restored = read_record()['properties']
        check(restored['TTL'] == values['ttl'] and restored['aRecords'] == [{'ipv4Address': values['correct']}],
              'record repair did not persist')
        yield 'record-restored'
    else:
        raise ValueError('expected healthy or incident')


def cleanup():
    url = record_url()
    status, _, _ = request('DELETE', url)
    check(status in (200, 202, 204, 404), f'record cleanup returned HTTP {status}')
    check(request('GET', url)[0] == 404, 'DNS record still exists')


if __name__ == '__main__':
    for step in run(sys.argv[1]):
        print(step, flush=True)
