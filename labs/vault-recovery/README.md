# Recover a deleted secret without losing version history

[Azure labs](../../README.md) · [Portfolio](https://github.com/wackymartinez07-cmd/cloud-sre-index) · `azure-05`

Two consumers pin different versions of the same secret. A lookup by name now returns **404**. Writing a replacement could make that lookup work again while leaving both consumers with the wrong version history. Can you restore the original versions?

![A soft-deleted secret is recovered through the deleted entry. Both pinned versions match their original digests.](architecture/run.png)

## Run it

[Set up the two checkouts](../../README.md#run-locally), then run these commands from `cloud-sre-index`:

```sh
./lab prepare azure-05
./lab demo azure-05
./lab verify azure-05
```

Compare the unversioned active lookup with the deleted-secret lookup. During soft deletion, the first must fail and the second must still find the entry.

## Recover the entry, then prove its identity

After Azure Resource Manager confirms the vault exists, the drill writes two synthetic versions. It records their IDs and SHA-256 digests without printing the values.

The drill soft-deletes the secret, locates the deleted entry and calls its recovery endpoint. It then reads each original version by ID and compares the bytes by digest. Verification also checks that the deleted entry is gone. Cleanup soft-deletes and purges the exercise secret.

[Input](fixtures/versions.json) · [Drill](src/drill.py) · [OpenTofu](infra/main.tf) · [Verification](tests/test_drill.py)

## What this tests locally

[Floci AZ Key Vault](https://github.com/floci-io/floci-az/blob/0.18.0/docs/services/key-vault.md) handles versioned reads separately and can serve data without an ARM deployment. That is why the drill checks the deployment first and uses the unversioned endpoint to observe deletion. It does not test access policies, purge protection, encryption at rest or managed recovery times.

<details>
<summary>Local architecture and diagram files</summary>

![The recovery path reads the soft-deleted entry and verifies both original versions.](architecture/local.svg)

[Diagram source](architecture/local.architecture.json) · [Interactive HTML](architecture/local.html) (open the downloaded file in a browser)

</details>

[Continue with azure-repair-queue](https://github.com/wackymartinez07-cmd/azure-repair-queue)
