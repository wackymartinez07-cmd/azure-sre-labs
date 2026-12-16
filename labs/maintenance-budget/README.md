# Two operators claim the last maintenance slot

[Azure labs](../../README.md) · [Portfolio](https://github.com/wackymartinez07-cmd/cloud-sre-index) · `azure-03`

Both operators read the same Table row. It has no owner. Both can truthfully say they saw a free slot. What stops them from starting two maintenance jobs?

![Concurrent conditional writes produce a single winner. The other operator gets HTTP 412 and declines. A third operator can claim after release.](architecture/run.png)

## Run it

[Set up the two checkouts](../../README.md#run-locally), then run these commands from `cloud-sre-index`:

```sh
./lab prepare azure-03
./lab demo azure-03
./lab verify azure-03
```

Do not predict whether `operator-a` or `operator-b` wins. Check that exactly one succeeds and that `operator-c` can claim only after release.

## The decision belongs to the write

Each client tries to replace the entity with `IfNotModified` and the ETag it read. The winner changes the ETag. The other client gets HTTP 412, reads the new owner and declines instead of forcing an unconditional upsert.

The winner releases the slot against the current ETag. A third client reads the released row and makes a new conditional claim. Verification checks all three states: one owner, no owner, then `operator-c`.

[Input](fixtures/slot.json) · [Drill](src/drill.py) · [OpenTofu](infra/main.tf) · [Verification](tests/test_drill.py)

## What this tests locally

A single [Floci AZ Table entity](https://github.com/floci-io/floci-az/blob/0.18.0/docs/services/table.md) represents the budget. This is a concurrency test on one record. It does not coordinate multiple tables, schedule actual maintenance or enforce operator permissions.

<details>
<summary>Local architecture and diagram files</summary>

![Only one conditional update can claim a free row with the observed ETag.](architecture/local.svg)

[Diagram source](architecture/local.architecture.json) · [Interactive HTML](architecture/local.html) (open the downloaded file in a browser)

</details>

[Next: correct an address without overwriting a newer edit](../private-dns-drift/README.md)
