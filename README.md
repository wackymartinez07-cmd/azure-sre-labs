# Azure incident labs

[Portfolio](https://github.com/wackymartinez07-cmd/cloud-sre-index) · [Choose a lab](#choose-a-lab) · [Run locally](#run-locally) · [Recorded checks](https://github.com/wackymartinez07-cmd/cloud-sre-index/blob/main/verification.json)

A queue worker updates a repair from revision 7 to 8 and tries to delete it with an old receipt. The delete fails, but the queue looks empty. Start with [the missing message](labs/lost-receipt/README.md) to find out whether the update survived.

![A stale receipt fails to delete the hidden message. Redelivery returns revision 8, and deletion with the latest receipt succeeds.](labs/lost-receipt/architecture/run.png)

## Choose a lab

| Lab | Incident | Evidence to look for |
|---|---|---|
| [`azure-01` · Blob Storage](labs/leader-lease/README.md) | Can the old leader overwrite its successor? | A stale lease ID gets 412. The new bytes survive. |
| [`azure-02` · Queue Storage](labs/lost-receipt/README.md) | Was the message deleted or just hidden? | The same ID comes back with revision 8 and a new receipt. |
| [`azure-03` · Table Storage](labs/maintenance-budget/README.md) | Who gets the last maintenance slot? | One claim wins. The slot can be claimed again after release. |
| [`azure-04` · Private DNS](labs/private-dns-drift/README.md) | Is it safe to retry a rejected update? | A fresh ETag restores the address and keeps the TTL. |
| [`azure-05` · Key Vault](labs/vault-recovery/README.md) | Can you restore a secret without changing version IDs? | Both original versions match their saved digests. |

## Run locally

Use an empty parent directory on Linux x86-64. You need access to both repositories, Python 3.11+, rootless Podman with user namespaces and cgroup v2, and public downloads during setup. No cloud account or cloud credentials are needed.

The runner checks Azure Resource Manager before it uses each data API. A successful data request alone cannot establish that the intended account or vault was deployed. The lab does not test managed retention or network routing.

```sh
git clone https://github.com/wackymartinez07-cmd/cloud-sre-index.git
git clone https://github.com/wackymartinez07-cmd/azure-sre-labs.git
cd cloud-sre-index
./lab prepare azure-02
./lab demo azure-02
./lab verify azure-02
```

Already have both checkouts? Run only the `./lab` commands from `cloud-sre-index`. To try a different lab, use its ID in all three commands. Keep the two directories side by side.

- `prepare` downloads the pinned tools and builds the runner.
- `demo` walks through the incident in a disposable pod. The screenshot shows selected output from a local run.
- `verify` starts fresh, checks the service state independently and fails if cleanup leaves resources behind.

Notice which part of the delivery changes. A message ID identifies the job. A pop receipt authorizes a particular update or delete. The drill forces visibility rather than waiting for a timeout.

## Take it further

[Azure repair queue](https://github.com/wackymartinez07-cmd/azure-repair-queue) combines queues, leases and conditional Table updates. See what the next worker can prove after the first dies mid-repair.
