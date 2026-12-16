# A queue message disappears after a failed delete

[Azure labs](../../README.md) · [Portfolio](https://github.com/wackymartinez07-cmd/cloud-sre-index) · `azure-02`

A worker receives “repair revision 7,” updates the job to revision 8 and tries to delete it with the receipt from the first delivery. The request fails, but the queue looks empty. Was the job lost?

![A stale receipt fails to delete the hidden message. Redelivery returns revision 8, and deletion with the latest receipt succeeds.](architecture/run.png)

## Run it

[Set up the two checkouts](../../README.md#run-locally), then run these commands from `cloud-sre-index`:

```sh
./lab prepare azure-02
./lab demo azure-02
./lab verify azure-02
```

Look for `PopReceiptMismatch`. The message ID stays the same across deliveries. The pop receipt does not.

## Hidden and deleted look alike

Peeking at the initial message leaves it available. Receiving it starts a visibility interval. Updating the body and visibility rotates the pop receipt, so the first receipt no longer authorizes deletion.

The drill sets visibility to zero rather than waiting for expiry. On the next receive, the body must say revision 8 and the dequeue count must have increased. Only then does the worker delete with the latest receipt. A separate receive checks that the queue is empty.

[Input](fixtures/message.json) · [Drill](src/drill.py) · [OpenTofu](infra/main.tf) · [Verification](tests/test_drill.py)

## What this tests locally

The [Floci AZ Queue service](https://github.com/floci-io/floci-az/blob/0.18.0/docs/services/queue.md) runs inside the pod. This checks the receipt lifecycle, not expiry timing or a dead-letter policy. For a retry that also has to repair a half-written job, see the [repair queue](https://github.com/wackymartinez07-cmd/azure-repair-queue).

<details>
<summary>Local architecture and diagram files</summary>

![The updated message becomes visible again, with a fresh receipt for deletion.](architecture/local.svg)

[Diagram source](architecture/local.architecture.json) · [Interactive HTML](architecture/local.html) (open the downloaded file in a browser)

</details>

[Next: serialize competing claims for one maintenance slot](../maintenance-budget/README.md)
