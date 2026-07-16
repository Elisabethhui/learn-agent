from __future__ import annotations

import unittest

from learning_agent.memory_governance import MemoryGovernanceStore, MemoryProposal
from learning_agent.runtime_policy import LEARNING_RUNTIME_POLICY


class MemoryGovernanceTest(unittest.TestCase):
    def test_stable_memory_can_promote_and_support_view_correct_delete_and_isolate(self) -> None:
        store = MemoryGovernanceStore()

        proposal = MemoryProposal(
            memory_id="memory-01",
            content="The learner prefers concrete examples first.",
            sensitivity="stable",
            validation_count=LEARNING_RUNTIME_POLICY.memory.validation_count_for_promotion,
            user_confirmed=True,
            provenance=("session-01", "user-confirmation"),
        )

        decision = store.decide(proposal)
        self.assertEqual(decision.destination, "long-term")
        self.assertIn("stable", decision.reason)

        entry = store.promote(proposal)
        self.assertEqual(entry.memory_id, "memory-01")
        self.assertEqual(entry.storage_tier, "long-term")
        self.assertEqual(store.view("memory-01").content, proposal.content)

        corrected = store.correct(
            "memory-01",
            content="The learner prefers worked examples before abstract summaries.",
            rationale="User clarified the preference.",
        )
        self.assertEqual(corrected.version, 2)
        self.assertEqual(store.view("memory-01").content, corrected.content)
        self.assertEqual(store.view("memory-01", version=1).status, "superseded")

        isolated = store.isolate("memory-01", scope="project-abc")
        self.assertEqual(isolated.visibility, "isolated")
        self.assertEqual(isolated.scope, "project-abc")
        self.assertEqual(store.retrievable_entries(), ())

        deleted = store.delete("memory-01")
        self.assertEqual(deleted.status, "deleted")
        self.assertEqual(store.view("memory-01", version=1).status, "superseded")
        self.assertEqual(store.active_entries(), ())

    def test_supersede_and_archive_keep_history_but_remove_active_memory(self) -> None:
        store = MemoryGovernanceStore()

        proposal = MemoryProposal(
            memory_id="memory-archive-01",
            content="The learner asked to remember a stable preference.",
            sensitivity="stable",
            validation_count=LEARNING_RUNTIME_POLICY.memory.validation_count_for_promotion,
            user_confirmed=True,
            provenance=("session-02", "user-confirmation"),
        )

        entry = store.promote(proposal)
        superseded = store.supersede(
            "memory-archive-01",
            content="The learner prefers worked examples before abstract summaries.",
            rationale="User clarified the preference.",
        )
        archived = store.archive("memory-archive-01", rationale="Retire the active copy but keep the audit trail.")

        self.assertEqual(entry.version, 1)
        self.assertEqual(superseded.version, 2)
        self.assertEqual(archived.status, "archived")
        self.assertEqual(store.view("memory-archive-01", version=1).status, "superseded")
        self.assertEqual(store.view("memory-archive-01", version=2).status, "archived")
        self.assertEqual(store.active_entries(), ())
        self.assertEqual(store.retrievable_entries(), ())

    def test_sensitive_memory_stays_out_of_general_long_term_retrieval_unless_explicitly_requested(self) -> None:
        store = MemoryGovernanceStore()

        proposal = MemoryProposal(
            memory_id="memory-02",
            content="The learner shared a private health detail.",
            sensitivity="sensitive",
            validation_count=LEARNING_RUNTIME_POLICY.memory.validation_count_for_promotion,
            user_confirmed=True,
            explicit_sensitive_request=False,
            provenance=("session-01",),
        )

        decision = store.decide(proposal)
        self.assertEqual(decision.destination, "short-term")
        self.assertIn("sensitive", decision.reason)

        explicit_proposal = MemoryProposal(
            memory_id="memory-03",
            content="The learner asked to remember a private preference.",
            sensitivity="sensitive",
            validation_count=LEARNING_RUNTIME_POLICY.memory.validation_count_for_promotion,
            user_confirmed=True,
            explicit_sensitive_request=True,
            provenance=("session-01", "explicit-request"),
        )

        explicit_decision = store.decide(explicit_proposal)
        self.assertEqual(explicit_decision.destination, "isolated-long-term")

        explicit_entry = store.submit(explicit_proposal)
        self.assertEqual(explicit_entry.visibility, "isolated")
        self.assertEqual(store.active_entries(), (explicit_entry,))
        self.assertEqual(store.retrievable_entries(), ())


if __name__ == "__main__":
    unittest.main()
