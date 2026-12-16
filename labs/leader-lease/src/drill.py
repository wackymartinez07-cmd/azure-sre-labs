import json
import sys
from pathlib import Path

from azure.core.exceptions import HttpResponseError, ResourceNotFoundError
from azure.storage.blob import BlobLeaseClient

from sandbox import WORK, check, storage

FIXTURE = Path(__file__).resolve().parent.parent / 'fixtures/leader.json'
CONTAINER = 'leaders'
BLOB = 'leader'
LEASE_A = WORK / 'leader-lease-a'


def blob():
    return storage('blob').get_blob_client(CONTAINER, BLOB)


def rejected(call, status):
    try:
        call()
    except HttpResponseError as exc:
        check(exc.status_code == status, f'expected HTTP {status}, got {exc.status_code}')
    else:
        raise AssertionError(f'expected HTTP {status}')


def run(phase):
    values = json.loads(FIXTURE.read_text())
    client = blob()
    if phase == 'healthy':
        storage('blob').create_container(CONTAINER)
        client.upload_blob(values['initial'].encode(), overwrite=False)
        lease = client.acquire_lease(lease_duration=-1)
        LEASE_A.write_text(lease.id)
        check(client.download_blob().readall() == values['initial'].encode(), 'initial leader changed')
        yield 'leader-a-locked'
    elif phase == 'incident':
        old_id = LEASE_A.read_text()
        rejected(lambda: client.acquire_lease(lease_duration=-1), 409)
        rejected(lambda: client.upload_blob(values['next'].encode(), overwrite=True), 412)
        check(client.download_blob().readall() == values['initial'].encode(), 'unleased overwrite succeeded')
        yield 'contender-blocked'
        BlobLeaseClient(client, lease_id=old_id).release()
        lease_b = client.acquire_lease(lease_duration=-1)
        check(lease_b.id != old_id, 'new holder reused stale lease')
        client.upload_blob(values['next'].encode(), overwrite=True, lease=lease_b)
        rejected(lambda: client.upload_blob(values['initial'].encode(), overwrite=True, lease=old_id), 412)
        check(client.download_blob().readall() == values['next'].encode(), 'stale lease changed leader')
        yield 'leader-b-locked'
        lease_b.release()
        yield 'leader-b-released'
    else:
        raise ValueError('expected healthy or incident')


def cleanup():
    if not (WORK / 'arm-verified').exists():
        return
    container = storage('blob').get_container_client(CONTAINER)
    try:
        container.delete_container()
    except ResourceNotFoundError:
        return
    try:
        container.get_container_properties()
    except ResourceNotFoundError:
        return
    raise AssertionError('leader container still exists')


if __name__ == '__main__':
    for step in run(sys.argv[1]):
        print(step, flush=True)
