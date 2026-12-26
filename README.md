<p align="center"><img src="assets/logo.png" alt="Blood Beacon" width="280"></p>

# Blood Beacon

**Status:** ✅ CAST — built and verified 2026-12-25
**Stance:** Open — Local. **Capabilities:** the first-party `pkg/http` package's declared set (`Clock`, `Fs`, `Net`, `Process`, `Random`, `Scheduler`) plus this spell's own `Fs` read of the policy file, the `Clock`, and `Stdio`.
**Writing:** the Ledger writing, cast on the Communion chain. Beacon speaks to COM-03, COM-06, COM-07, and COM-11. No COM gate is marked passed by this chapter; the battery stands 0/12.

The spell reads one public node's own account of itself (server_info) and returns it in a normalized shape with provenance. The spell speaks exactly one method, `server_info`. **The spell never signs. The spell never submits.** No code path in this spell builds a transaction.

## Protocol

```
$ blood_beacon fixtures/policy-testnet.txt
BEACON build_version=3.5.0 hostid=GUN network_id=1 server_state=full peers=114 load_factor=1 io_latency_ms=1 complete_ledgers=16295-794978 uptime=192641 validated_seq=794978 validated_hash=80D9343298EF781351AAE3C88C8FB50532BF305C236970BCD0A2AF2FB786632B last_close_s=2 proposers=6
WITNESS node=http://s.altnet.rippletest.net:51234/ ledger_index=794978 retrieved_unix=1798243416 validated=true
```

The full verdict set and the failure modes stand in [SPELL.md](SPELL.md) and in the source header of `main.blood`.

## Proof tier

The headline proof is a **live read**: the cross-check compares the spell's live server_info against a control fetched in the same run, on the fields a node cannot disagree with itself about, and verifies the spell's (sequence, hash) pair against a control ledger read at that sequence.

## Caller

`beacon.py` is the independent cross-check. It ports the render to Python and runs the Blood binary against the lab double and against the live testnet node with a non-Blood control.

- `python3 beacon.py check` — every line must read AGREE

## Receipts (2026-12-25)

- `blood check` ok · `blood lint` 0 findings · `blood test` **3 of 3**
- Binary: `blood_beacon`, 1,863,872 bytes, native ELF
- Lab run: Blood Mock served the recorded fixture (a real server_info response captured 2026-12-25, ledger 794088) and the spell rendered it whole
- Live run: the spell read the live testnet node and matched the control on build version, network id, server state, and load factor; the node's validated (sequence, hash) pair verified against a control ledger read at that sequence
- Cross-check: `beacon.py check` — **AGREE** on all 3 cases

## The law

Blood is an early pre-alpha language. Nothing in this org touches keys, payments, or production systems. Every spell declares its reach in its own source, and the compiler enforces the declaration. A manifest describes intent. Only the compiler, the execution environment, and independent tests enforce it.

*Agents bound by Blood.*
