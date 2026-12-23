# Mamuto

A small, flexible **GPU gateway and scheduler** for local LLM and media servers.
One front door in front of several model servers (llama.cpp, TTS, image, ASR, ...) that
decides *which model lives on which GPU, when to load or unload it, and which request goes where*.

Clients just ask for a model (or a model family) and are never turned away just because a GPU is busy:
Mamuto queues the request, holds the connection open and answers with `503`/`429` + `Retry-After` only
when it is really overloaded.

## Ideas (see `docs/`)

- **One gateway owns placement.** GPU, instance and load distribution live in one place; upstream
  gateways and model registries keep no state about it.
- **Pure decision core.** `mamuto/planer.py` has no GPU, no network and no clock access
  (time is passed in). Given the current state and a request it returns a decision:
  `send | load | swap | wait | timeout | error`. Easy to test and to simulate (`tests/`); engine adapters (llama.cpp, Ollama, vLLM, Strata, ...) and Hugging Face as model source are planned (`docs/ENGINES.md`).
- **Families and variants.** A request names a family (e.g. a 97K-context and a 256K-context
  build of one model). An already loaded variant with a free slot is used, even a bigger one.
  Nothing is swapped just to shrink; if a load is needed anyway, the smallest fitting variant wins.
- **Fair queue.** Priority 0 (VIP) first, otherwise fair share per user (virtual time), bundling of
  requests for the same model, ETA and queue position in response headers
  (`X-User`, `X-Tor-Prio`, `X-Tor-Max-Wait`, `X-Tor-Request-Id`, `X-Tor-Queue-Position`, `X-Tor-Queue-Eta`, `GET /queue`).
- **Multi-card sets.** Models that need several GPUs only load when all of them are free; never half a swap.
- **Instances.** The same service can run on several cards at once to spread load
  (example: two text-to-speech instances on two GPUs).
- **Robust by design.** Loading is never cancelled when a client disconnects, stream aborts are
  reported as explicit errors, foreign GPU holders (e.g. a leftover CUDA context) are detected and named.
- **Shadow mode first.** The planner can run beside the existing gateway and only log what it *would* do.

## Status

Early. The decision core, the tables-as-data and a simulation test suite exist and pass; the live
integration is still the gateway the plans were written for. `mamuto/tabellen.py` is a **site
configuration example** (cards, sets, families, ports) and will become a loadable config file
(YAML/JSON) so that no site-specific names live in the code.

```
PYTHONPATH=. python3 -m unittest tests.test_sim     # 23 tests, standard library only
```

## Layout

| Path | What |
|---|---|
| `mamuto/planer.py` | decision core: `entscheide`, `waehle_variante`, `Schlange`, statistics |
| `mamuto/tabellen.py` | example site config (sets, families, port conflicts) |
| `tests/test_sim.py` | simulation tests of the core |
| `docs/SPEC.md`, `docs/TESTSPEC.md` | specification of the core and its tests |
| `docs/PLAN.md` | step-by-step plan (stages E0-E9) with decisions and measurements |
| `docs/IDEEN.md` | ideas and planned extensions |
| `docs/OFFEN.md` | open questions (not invented, just listed) |
| `docs/corpus/` | analyses of the existing gateway the plan is based on |

Most documents are in German; the code identifiers are mixed German/English for historical reasons.
No license has been chosen yet.
