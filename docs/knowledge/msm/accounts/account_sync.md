# Account Sync

Install [ms-markets-connectors](https://github.com/MainSequence-Markets/ms-markets-connectors)
to request and observe a broker account sync. Import the request, result and operation from
`ms_markets_connectors.contracts.account_sync`. See the [wire contract and examples](https://github.com/MainSequence-Markets/ms-markets-connectors/blob/main/docs/account_sync.md).

Markets owns the registered account, holdings set, target and virtual fund allocation.
The connector owns authorization, the broker snapshot and the progress record.
Existing users of `msm.api.http` must update their import before upgrading Markets.
