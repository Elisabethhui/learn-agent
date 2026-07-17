# Long-Term Memory Retention and Expiration Rules

Status: Draft

This note turns primary-source memory guidance into a product recommendation for the learning agent.

## 1. Research Question

What should the learning agent keep in long-term memory, what should expire, what should be user-overridable, and how should contradictions be handled?

## 2. Evidence Summary

### OpenAI memory behavior

- OpenAI’s Memory FAQ says memory helps ChatGPT remember useful context from chats, files, and connected apps, and that memory can be enabled or disabled at any time.
- OpenAI says the memory summary should capture the most important details but will not include everything the system remembers.
- OpenAI says “Don’t mention this again” reduces future references but does not delete the information.
- OpenAI says full deletion requires deleting every source where the information appears, including past chats, archived chats, files, the memory summary, and connected apps.
- OpenAI’s “Reference saved memories” page says saved memories are kept until you delete them, while details from past chats can change over time as the system updates what is more helpful to remember.
- OpenAI says ChatGPT is trained not to proactively remember sensitive information such as health details unless explicitly asked to do so.
- OpenAI’s project documentation says projects have built-in memory and can remember chats and files uploaded in a project.

### Memory architecture research

- MemGPT frames memory as a tiered system, with a working context plus external storage, so the agent can page relevant information in and out of context.
- A recent survey of agent memory architectures describes retrieval as a weighted mix of recency, relevance, and importance, and notes that quality gates such as confidence scoring, contradiction checking, and periodic expiration are necessary but underdeveloped.
- The same survey also describes hierarchical memory with main context, recall storage, and archival storage as a practical pattern for long-running agents.

## 3. Recommended Memory Classes

The learning agent should split memory into the following classes:

| Memory class | What belongs here | Default retention |
|---|---|---|
| Session context | Current conversation state, current question, temporary plan details, in-progress clarification | Keep only for the active session or until the session becomes irrelevant |
| Short-term memory | Near-term learning context, current stage, current mistaken answer, active review queue | Keep while the target or stage remains active; decay when no longer referenced |
| Long-term stable memory | Confirmed user preferences, repeated mistake patterns, durable weak points, confirmed learning goals, stable pacing preferences | Keep until user deletes, corrects, or supersedes it |
| Sensitive memory | Health, legal, financial, emotional, or otherwise high-risk personal details | Do not store by default; store only with explicit user request and clear isolation |
| Provenance memory | Why a memory exists, where it came from, what evidence supports it, what version it replaced | Keep as long as the associated memory record exists |

## 4. Recommended Retention Rules

### 4.1 Session context

- Keep during the active chat or active learning session.
- Drop when the session closes or when the context is superseded by a new target or curriculum.
- Never promote raw session context directly into long-term memory without a decision step.

### 4.2 Short-term memory

- Keep while it remains useful for the current target, stage, or review cycle.
- Decay it when it has not been referenced for a while or when the user changes target.
- Move the useful residue into long-term memory only after confirmation or repeated evidence.

### 4.3 Long-term stable memory

- Keep confirmed preferences, recurring mistakes, weak points, and stable learning behaviors until the user deletes or corrects them.
- Keep a version history so later corrections do not erase provenance.
- Use confidence thresholds and contradiction checks before promoting anything into this tier.

### 4.4 Sensitive memory

- Do not proactively remember sensitive information unless the user explicitly asks for it to be remembered.
- If stored, isolate it from general retrieval and make deletion easy.
- If the user says “don’t mention this again,” suppress references but do not treat that as a full deletion.

### 4.5 Contradicted memory

- If a memory is contradicted by stronger evidence, do not keep it active in retrieval.
- Move it to an archived or superseded state.
- Preserve the reason for the change and the evidence that caused it.

## 5. Recommended Expiration and Decay Policy

The sources do not prescribe exact TTLs, so the numbers below are a product recommendation based on the research pattern of periodic expiration and tiered memory.

| Memory type | Recommended default | Why |
|---|---|---|
| Session context | Expire at session end or after clear inactivity | Keeps transient noise out of durable memory |
| Clarification candidates | Expire after target stabilizes | These are decision scaffolds, not stable knowledge |
| Draft-stage memories | Expire or demote after the related content is canonicalized | Prevents duplicate or conflicting entries |
| Stable preferences | No time-based expiry; review only when contradicted or user-edited | Preferences tend to remain useful until the user changes them |
| Mistakes / weak points | Soft-decay after repeated success or long non-use; keep history | Weak points should be revisited but not treated as permanent truth |
| Sensitive details | No default retention; explicit opt-in only | Reduces privacy risk |
| Superseded memories | Archive immediately from active retrieval; purge later if policy allows | Preserves auditability without polluting retrieval |

Recommended soft-decay behavior:

- If a stable memory has not been referenced for a long time, lower its retrieval priority rather than deleting it immediately.
- If the user keeps confirming it, renew it.
- If the user contradicts it, supersede it and stop using it in active planning.

## 6. Recommended User-Control Rules

The product should expose four user actions on long-term memory:

| User action | Meaning | System effect |
|---|---|---|
| View | Show what was remembered | Reveal memory and provenance |
| Correct | Change the content | Create a new version and mark the old one superseded |
| Delete | Remove the memory | Remove from active retrieval and delete according to policy |
| Isolate | Keep the memory but stop broad reuse | Restrict retrieval to the relevant target or project scope |

The research supports this control pattern:

- OpenAI allows users to view, update, delete, and turn memory off.
- OpenAI also distinguishes between “don’t mention this again” and full deletion.

## 7. Recommended Promotion Rules

Only promote memory into long-term storage when at least one of these is true:

- the user explicitly confirmed it as important
- the fact repeated across multiple sessions
- the memory is a durable preference, mistake pattern, or learning behavior
- the memory is needed for safe continuity and does not contain sensitive content

Do not promote memory when:

- it is purely temporary session context
- it is a one-off clarification scaffold
- it is low-confidence or contradictory
- it is sensitive and not explicitly requested for storage

This is an inference from the source material and the agent-memory literature.

## 8. Recommended Retrieval Rules

When retrieving long-term memory, use a weighted mix of:

- recency
- relevance to the current target
- importance / stability
- contradiction risk
- user consent scope

This aligns with the memory literature that scores memories using recency, relevance, and importance, and then applies quality gates.

Recommended retrieval policy:

- Prefer stable preferences and confirmed weak points.
- Down-rank stale or low-confidence entries.
- Suppress archived or superseded entries unless the user asks for history.
- Keep sensitive memory out of general retrieval unless the user explicitly requested it.

## 9. Recommended Deletion and Audit Rules

- Deleting a memory should remove it from active retrieval immediately.
- If the memory exists in multiple sources, delete it from each source that can still surface it.
- Keep a deletion record and provenance trail so the system can explain why something disappeared.
- If the user turns memory back on later, only rebuild from sources that still remain and are still allowed.

This is directly consistent with OpenAI’s guidance that full deletion may require removing all sources where the information appears.

## 10. Boundary Cases That Need Special Handling

| Boundary case | Risk | Recommended handling |
|---|---|---|
| A temporary target gets promoted too early | Pollutes long-term memory with unstable intent | Keep in short-term memory until repeated confirmation |
| A user mistake becomes a permanent label | Over-generalization | Store as a pattern with confidence and versioning, not as a fixed identity |
| Sensitive information enters memory accidentally | Privacy and trust risk | Suppress by default, isolate if stored, allow direct deletion |
| Old memory conflicts with new evidence | Stale behavior | Archive the old memory and promote the newer one |
| Project-specific facts leak into global memory | Scope bleed | Tag by scope and keep project-local memories isolated |

## 11. Recommended Default Policy Text

For the learning agent, the default policy should be:

- Keep only stable, user-confirmed learning information in long-term memory.
- Keep transient context in short-term memory only.
- Never proactively retain sensitive information unless explicitly requested.
- Treat contradiction as a reason to supersede, not to silently overwrite.
- Give the user control to view, correct, delete, and isolate memory.
- Use periodic decay and confidence checks, not blanket expiration for everything.

## 12. Open Questions

- What exact soft-decay window should be used for weak points and stale preferences?
- Should superseded memories be retained for audit only, or also kept for user-visible history?
- Should project-local memory be allowed to flow into global long-term memory automatically?
- Should isolated memories be searchable only within their target or also within the same user profile?
- How should the system treat memory extracted from uploaded source material versus user-authored statements?

## 13. Sources

- [OpenAI Memory FAQ](https://help.openai.com/en/articles/8590148-memory-faq)
- [OpenAI Reference Saved Memories](https://help.openai.com/en/articles/11146739-how-does-reference-saved-memories-work)
- [Projects in ChatGPT](https://help.openai.com/en/articles/10169521-projects-in-chatgpt)
- [Your Year with ChatGPT FAQ](https://help.openai.com/en/articles/20001042-your-year-with-chatgpt-faqs)
- [File Storage and Library in ChatGPT](https://help.openai.com/en/articles/20001052-file-storage-and-library-in-chatgpt)
- [MemGPT: Towards LLMs as Operating Systems](https://arxiv.org/pdf/2310.08560)
- [Memory for Autonomous LLM Agents: Mechanisms, Evaluation, and Emerging Frontiers](https://arxiv.org/pdf/2603.07670)
