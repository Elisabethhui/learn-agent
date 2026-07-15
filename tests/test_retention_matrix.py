from __future__ import annotations

import unittest

from learning_agent.retention_matrix import (
    DataClass,
    HardDeleteScope,
    LifecycleSurface,
    RetentionAction,
    RetentionMatrix,
    TombstoneScope,
)


class RetentionMatrixTest(unittest.TestCase):
    def setUp(self) -> None:
        self.matrix = RetentionMatrix.default()

    def test_matrix_covers_the_full_retention_surface_without_overlap(self) -> None:
        self.assertEqual(
            self.matrix.data_classes(),
            (
                DataClass.SOURCE_MATERIAL,
                DataClass.DRAFT,
                DataClass.CANONICAL,
                DataClass.SHORT_TERM_MEMORY,
                DataClass.LONG_TERM_MEMORY,
                DataClass.EVENTS,
                DataClass.TRACE,
                DataClass.VERSION_HISTORY,
            ),
        )

        self.assertEqual(
            self.matrix.user_visible_data_classes(),
            (
                DataClass.SOURCE_MATERIAL,
                DataClass.DRAFT,
                DataClass.CANONICAL,
                DataClass.LONG_TERM_MEMORY,
                DataClass.VERSION_HISTORY,
            ),
        )
        self.assertEqual(
            self.matrix.system_internal_data_classes(),
            (
                DataClass.SHORT_TERM_MEMORY,
                DataClass.EVENTS,
                DataClass.TRACE,
            ),
        )

        for data_class in self.matrix.data_classes():
            rule = self.matrix.rule_for(data_class)
            self.assertIn(rule.surface, tuple(LifecycleSurface))
            self.assertIn(rule.default_action, tuple(RetentionAction))
            self.assertIn(rule.tombstone_scope, tuple(TombstoneScope))
            self.assertIn(rule.hard_delete_scope, tuple(HardDeleteScope))

    def test_each_data_class_has_an_explicit_lifecycle_contract(self) -> None:
        source = self.matrix.rule_for(DataClass.SOURCE_MATERIAL)
        draft = self.matrix.rule_for(DataClass.DRAFT)
        canonical = self.matrix.rule_for(DataClass.CANONICAL)
        short_term = self.matrix.rule_for(DataClass.SHORT_TERM_MEMORY)
        long_term = self.matrix.rule_for(DataClass.LONG_TERM_MEMORY)
        events = self.matrix.rule_for(DataClass.EVENTS)
        trace = self.matrix.rule_for(DataClass.TRACE)
        version_history = self.matrix.rule_for(DataClass.VERSION_HISTORY)

        self.assertEqual(source.surface, LifecycleSurface.USER_AUDITABLE)
        self.assertEqual(source.default_action, RetentionAction.RETAIN)
        self.assertEqual(source.tombstone_scope, TombstoneScope.CURRENT_RECORD)
        self.assertEqual(source.hard_delete_scope, HardDeleteScope.PAYLOAD)
        self.assertTrue(source.preserve_history)

        self.assertEqual(draft.surface, LifecycleSurface.USER_VISIBLE)
        self.assertEqual(draft.on_supersede, RetentionAction.ARCHIVE)
        self.assertEqual(draft.on_user_delete, RetentionAction.TOMBSTONE)
        self.assertEqual(draft.hard_delete_scope, HardDeleteScope.NONE)
        self.assertTrue(draft.preserve_history)
        self.assertEqual(draft.migration_target, "04-canonical")

        self.assertEqual(canonical.surface, LifecycleSurface.USER_VISIBLE)
        self.assertEqual(canonical.on_supersede, RetentionAction.TOMBSTONE)
        self.assertEqual(canonical.on_user_delete, RetentionAction.TOMBSTONE)
        self.assertEqual(canonical.hard_delete_scope, HardDeleteScope.NONE)
        self.assertTrue(canonical.preserve_history)

        self.assertEqual(short_term.surface, LifecycleSurface.SYSTEM_INTERNAL)
        self.assertEqual(short_term.default_action, RetentionAction.EXPIRE)
        self.assertEqual(short_term.on_user_delete, RetentionAction.HARD_DELETE)
        self.assertEqual(short_term.hard_delete_scope, HardDeleteScope.RECORD)
        self.assertFalse(short_term.preserve_history)

        self.assertEqual(long_term.surface, LifecycleSurface.USER_AUDITABLE)
        self.assertEqual(long_term.on_supersede, RetentionAction.TOMBSTONE)
        self.assertEqual(long_term.on_user_delete, RetentionAction.TOMBSTONE)
        self.assertEqual(long_term.hard_delete_scope, HardDeleteScope.NONE)
        self.assertTrue(long_term.preserve_history)

        self.assertEqual(events.surface, LifecycleSurface.SYSTEM_INTERNAL)
        self.assertEqual(events.default_action, RetentionAction.RETAIN)
        self.assertEqual(events.on_user_delete, RetentionAction.ARCHIVE)
        self.assertEqual(events.hard_delete_scope, HardDeleteScope.NONE)
        self.assertTrue(events.preserve_history)

        self.assertEqual(trace.surface, LifecycleSurface.SYSTEM_INTERNAL)
        self.assertEqual(trace.on_user_delete, RetentionAction.ARCHIVE)
        self.assertEqual(trace.hard_delete_scope, HardDeleteScope.NONE)
        self.assertTrue(trace.preserve_history)

        self.assertEqual(version_history.surface, LifecycleSurface.USER_AUDITABLE)
        self.assertEqual(version_history.on_user_delete, RetentionAction.TOMBSTONE)
        self.assertEqual(version_history.on_policy_expire, RetentionAction.ARCHIVE)
        self.assertEqual(version_history.hard_delete_scope, HardDeleteScope.NONE)
        self.assertTrue(version_history.preserve_history)


if __name__ == "__main__":
    unittest.main()
