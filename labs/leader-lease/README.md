# A new leader takes over. Can the old one still write?

[Azure labs](../../README.md) · [Portfolio](https://github.com/wackymartinez07-cmd/cloud-sre-index) · `azure-01`

Worker A holds the lease on a blob containing `leader-A`. Worker B wants to take over, but A still has a copy of its lease ID. The handoff is only safe if the store itself refuses the stale write.

![The blob rejects a competing lease and an unleased overwrite. After the handoff, B’s value survives a write with A’s old lease ID.](architecture/run.png)

## Run it

[Set up the two checkouts](../../README.md#run-locally), then run these commands from `cloud-sre-index`:

```sh
./lab prepare azure-01
./lab demo azure-01
./lab verify azure-01
```

Compare the **409** on a competing lease request with the **412** on a write without the current lease. They protect different operations.

## Follow the lease across the handoff

While A holds the lease, B cannot acquire it or overwrite the blob. Read the bytes to confirm that the rejected write left `leader-A` intact.

A releases the lease. B acquires a new one and writes `leader-B`. The drill submits A’s delayed write with its old ID. Verification checks B’s bytes and the lease state, then confirms the lease is available again after B releases it.

[Input](fixtures/leader.json) · [Drill](src/drill.py) · [OpenTofu](infra/main.tf) · [Verification](tests/test_drill.py)

## What this tests locally

OpenTofu deploys a storage account. The application creates and later deletes the container, even if the exercise stops with a lease held. The [Floci AZ Blob service](https://github.com/floci-io/floci-az/blob/0.18.0/docs/services/blob.md) keeps leases in memory. The exercise tests stale writes, not leadership across service restarts.

<details>
<summary>Local architecture and diagram files</summary>

![A blob lease protects the record during the transition from leader A to leader B.](architecture/local.svg)

[Diagram source](architecture/local.architecture.json) · [Interactive HTML](architecture/local.html) (open the downloaded file in a browser)

</details>

[Next: recover a queue message after a stale delete](../lost-receipt/README.md)
