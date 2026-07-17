# Learning Agent Prototype

Throwaway interaction prototype for the learning agent design.

## What this validates

- Prompt shapes for target clarification, baseline, review probe, and target revision
- UI presentation for chat, panel, and timeline variants
- Exact no-source fallback ordering
- State visibility during scenario transitions

## Run

```bash
python3 -m http.server 4173 -d /Users/huguoqing/zzzhu/code/exp/RAG/vibe/template-files/.scratch/learning-agent-system/prototype
```

Then open:

```text
http://127.0.0.1:4173/
```

Use `?scenario=vague_target&view=chat` or switch to `panel` / `timeline` from the floating bar.

## Scenarios

- `vague_target`
- `no_source`
- `baseline`
- `review_probe`
- `target_change`

## Notes

This is disposable. If the interaction shapes feel right, fold the conclusions back into the design docs and delete or replace the prototype.
