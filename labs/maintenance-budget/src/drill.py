from concurrent.futures import ThreadPoolExecutor
import json
import sys
from pathlib import Path
from threading import Barrier

from azure.core import MatchConditions
from azure.core.exceptions import HttpResponseError, ResourceNotFoundError
from azure.data.tables import UpdateMode

from sandbox import WORK, check, storage

FIXTURE = Path(__file__).resolve().parent.parent / 'fixtures/slot.json'
TABLE = 'Maintenance'


def table():
    return storage('table').get_table_client(TABLE)


def run(phase):
    fixture = json.loads(FIXTURE.read_text())
    partition, row = fixture['partition'], fixture['row']
    client = table()
    if phase == 'healthy':
        client.create_table()
        client.create_entity({'PartitionKey': partition, 'RowKey': row, 'owner': ''})
        check(client.get_entity(partition, row)['owner'] == '', 'slot was not free')
        yield 'slot-free'
    elif phase == 'incident':
        snapshots = [table().get_entity(partition, row) for _ in range(2)]
        etags = [item.metadata['etag'] for item in snapshots]
        check(all(item['owner'] == '' for item in snapshots) and etags[0] == etags[1],
              'operators did not read the same free slot')
        barrier = Barrier(2, timeout=10)

        def claim(index):
            contender = table()
            barrier.wait()
            try:
                contender.update_entity(
                    {'PartitionKey': partition, 'RowKey': row, 'owner': fixture['owners'][index]},
                    mode=UpdateMode.REPLACE, etag=etags[index], match_condition=MatchConditions.IfNotModified)
                return True, fixture['owners'][index]
            except HttpResponseError as exc:
                check(exc.status_code == 412, f'claim failed with HTTP {exc.status_code}, not 412')
                observed = contender.get_entity(partition, row)
                check(observed['owner'] != '', 'loser did not observe an occupied slot')
                return False, observed['owner']

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(claim, range(2)))
        check(sum(won for won, _ in results) == 1, 'expected exactly one concurrent claim')
        winner = next(owner for won, owner in results if won)
        check(all(owner == winner for _, owner in results), 'loser did not observe the winning claim')
        current = table().get_entity(partition, row)
        check(current['owner'] == winner, 'winning claim is not visible')
        yield 'one-claim-won'
        client.update_entity({'PartitionKey': partition, 'RowKey': row, 'owner': ''},
                             mode=UpdateMode.REPLACE, etag=current.metadata['etag'],
                             match_condition=MatchConditions.IfNotModified)
        released = table().get_entity(partition, row)
        check(released['owner'] == '', 'slot was not released')
        yield 'slot-released'
        client.update_entity({'PartitionKey': partition, 'RowKey': row, 'owner': fixture['owners'][2]},
                             mode=UpdateMode.REPLACE, etag=released.metadata['etag'],
                             match_condition=MatchConditions.IfNotModified)
        check(table().get_entity(partition, row)['owner'] == fixture['owners'][2], 'new claim failed')
        yield 'new-claim-won'
    else:
        raise ValueError('expected healthy or incident')


def cleanup():
    if not (WORK / 'arm-verified').exists():
        return
    client = table()
    try:
        client.delete_table()
    except ResourceNotFoundError:
        return
    try:
        client.get_table_access_policy()
    except ResourceNotFoundError:
        return
    raise AssertionError('maintenance table still exists')


if __name__ == '__main__':
    for step in run(sys.argv[1]):
        print(step, flush=True)
