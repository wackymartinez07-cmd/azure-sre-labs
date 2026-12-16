# Fix a private DNS record without overwriting a newer edit

[Azure labs](../../README.md) · [Portfolio](https://github.com/wackymartinez07-cmd/cloud-sre-index) · `azure-04`

The desired address for `api.svc.internal` is `10.0.0.4`. An out-of-band update changes it to `10.0.0.5`. Your repair has the right address but an old ETag. Should Azure Resource Manager accept it?

![ARM rejects a stale repair with HTTP 412. A fresh read allows the address to return to 10.0.0.4 with TTL 60.](architecture/run.png)

## Run it

[Set up the two checkouts](../../README.md#run-locally), then run these commands from `cloud-sre-index`:

```sh
./lab prepare azure-04
./lab demo azure-04
./lab verify azure-04
```

The first correction should fail. Check that the rejected write changes neither the stored address nor the ETag before the drill retries.

## A correct value can still be a stale write

OpenTofu owns the resource group and the `svc.internal` zone. The application creates the A record and saves its ETag. Once the address changes, a conditional correction using that ETag must return **HTTP 412**.

Read the current record and compare it with the desired address. The drill sends the correction with the newly observed ETag. The independent ARM read checks for `10.0.0.4`, a TTL of 60 seconds and a new ETag. Cleanup removes the record before the zone.

[Input](fixtures/record.json) · [Drill](src/drill.py) · [OpenTofu](infra/main.tf) · [Verification](tests/test_drill.py)

## What this tests locally

The [private DNS model](https://github.com/floci-io/floci-az/blob/0.18.0/docs/services/network.md) exposes ARM records. The drill sends no DNS queries. A correct record here says nothing about a resolver cache, client traffic or private network access.

<details>
<summary>Local architecture and diagram files</summary>

![The client reads the updated ARM record before a conditional correction.](architecture/local.svg)

[Diagram source](architecture/local.architecture.json) · [Interactive HTML](architecture/local.html) (open the downloaded file in a browser)

</details>

[Next: recover both versions of a deleted secret](../vault-recovery/README.md)
