from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class DataClass(Enum):
    SOURCE_MATERIAL = "source_material"
    DRAFT = "draft"
    CANONICAL = "canonical"
    SHORT_TERM_MEMORY = "short_term_memory"
    LONG_TERM_MEMORY = "long_term_memory"
    EVENTS = "events"
    TRACE = "trace"
    VERSION_HISTORY = "version_history"


class LifecycleSurface(Enum):
    USER_VISIBLE = "user-visible"
    USER_AUDITABLE = "user-auditable"
    SYSTEM_INTERNAL = "system-internal"


class RetentionAction(Enum):
    RETAIN = "retain"
    TOMBSTONE = "tombstone"
    ARCHIVE = "archive"
    MIGRATE = "migrate"
    EXPIRE = "expire"
    HARD_DELETE = "hard-delete"


class TombstoneScope(Enum):
    NONE = "none"
    CURRENT_RECORD = "current-record"
    CURRENT_VERSION = "current-version"
    LINEAGE = "lineage"


class HardDeleteScope(Enum):
    NONE = "none"
    RECORD = "record"
    PAYLOAD = "payload"


@dataclass(frozen=True)
class RetentionRule:
    data_class: DataClass
    surface: LifecycleSurface
    default_action: RetentionAction
    on_supersede: RetentionAction
    on_user_delete: RetentionAction
    on_policy_expire: RetentionAction
    tombstone_scope: TombstoneScope
    hard_delete_scope: HardDeleteScope
    preserve_history: bool
    archive_target: str | None = None
    migration_target: str | None = None
    notes: str = ""


@dataclass(frozen=True)
class RetentionMatrix:
    rules: tuple[RetentionRule, ...]

    @classmethod
    def default(cls) -> "RetentionMatrix":
        return cls(
            rules=(
                RetentionRule(
                    data_class=DataClass.SOURCE_MATERIAL,
                    surface=LifecycleSurface.USER_AUDITABLE,
                    default_action=RetentionAction.RETAIN,
                    on_supersede=RetentionAction.ARCHIVE,
                    on_user_delete=RetentionAction.HARD_DELETE,
                    on_policy_expire=RetentionAction.ARCHIVE,
                    tombstone_scope=TombstoneScope.CURRENT_RECORD,
                    hard_delete_scope=HardDeleteScope.PAYLOAD,
                    preserve_history=True,
                    archive_target="99-archive",
                    notes=(
                        "Raw payloads may be purged when authorized, but provenance and derived history remain "
                        "tombstoned or archived rather than erased."
                    ),
                ),
                RetentionRule(
                    data_class=DataClass.DRAFT,
                    surface=LifecycleSurface.USER_VISIBLE,
                    default_action=RetentionAction.RETAIN,
                    on_supersede=RetentionAction.ARCHIVE,
                    on_user_delete=RetentionAction.TOMBSTONE,
                    on_policy_expire=RetentionAction.ARCHIVE,
                    tombstone_scope=TombstoneScope.CURRENT_RECORD,
                    hard_delete_scope=HardDeleteScope.NONE,
                    preserve_history=True,
                    archive_target="99-archive",
                    migration_target="04-canonical",
                    notes="Drafts stay editable and versioned until they are promoted or explicitly retired.",
                ),
                RetentionRule(
                    data_class=DataClass.CANONICAL,
                    surface=LifecycleSurface.USER_VISIBLE,
                    default_action=RetentionAction.RETAIN,
                    on_supersede=RetentionAction.TOMBSTONE,
                    on_user_delete=RetentionAction.TOMBSTONE,
                    on_policy_expire=RetentionAction.ARCHIVE,
                    tombstone_scope=TombstoneScope.CURRENT_VERSION,
                    hard_delete_scope=HardDeleteScope.NONE,
                    preserve_history=True,
                    archive_target="99-archive",
                    notes="Canonical entries keep history and rationale; only the current version is tombstoned.",
                ),
                RetentionRule(
                    data_class=DataClass.SHORT_TERM_MEMORY,
                    surface=LifecycleSurface.SYSTEM_INTERNAL,
                    default_action=RetentionAction.EXPIRE,
                    on_supersede=RetentionAction.EXPIRE,
                    on_user_delete=RetentionAction.HARD_DELETE,
                    on_policy_expire=RetentionAction.EXPIRE,
                    tombstone_scope=TombstoneScope.NONE,
                    hard_delete_scope=HardDeleteScope.RECORD,
                    preserve_history=False,
                    notes="Short-term memory is transient session state and can be discarded without history.",
                ),
                RetentionRule(
                    data_class=DataClass.LONG_TERM_MEMORY,
                    surface=LifecycleSurface.USER_AUDITABLE,
                    default_action=RetentionAction.RETAIN,
                    on_supersede=RetentionAction.TOMBSTONE,
                    on_user_delete=RetentionAction.TOMBSTONE,
                    on_policy_expire=RetentionAction.ARCHIVE,
                    tombstone_scope=TombstoneScope.CURRENT_VERSION,
                    hard_delete_scope=HardDeleteScope.NONE,
                    preserve_history=True,
                    archive_target="99-archive",
                    notes=(
                        "Long-term memory keeps version history, user controls, and provenance while the active "
                        "version can be superseded or isolated."
                    ),
                ),
                RetentionRule(
                    data_class=DataClass.EVENTS,
                    surface=LifecycleSurface.SYSTEM_INTERNAL,
                    default_action=RetentionAction.RETAIN,
                    on_supersede=RetentionAction.RETAIN,
                    on_user_delete=RetentionAction.ARCHIVE,
                    on_policy_expire=RetentionAction.ARCHIVE,
                    tombstone_scope=TombstoneScope.NONE,
                    hard_delete_scope=HardDeleteScope.NONE,
                    preserve_history=True,
                    archive_target="99-archive",
                    notes="Runtime events are append-only replay material and stay history-preserving.",
                ),
                RetentionRule(
                    data_class=DataClass.TRACE,
                    surface=LifecycleSurface.SYSTEM_INTERNAL,
                    default_action=RetentionAction.RETAIN,
                    on_supersede=RetentionAction.RETAIN,
                    on_user_delete=RetentionAction.ARCHIVE,
                    on_policy_expire=RetentionAction.ARCHIVE,
                    tombstone_scope=TombstoneScope.NONE,
                    hard_delete_scope=HardDeleteScope.NONE,
                    preserve_history=True,
                    archive_target="99-archive",
                    notes="Traces are internal observability artifacts and are retained for replay and audit.",
                ),
                RetentionRule(
                    data_class=DataClass.VERSION_HISTORY,
                    surface=LifecycleSurface.USER_AUDITABLE,
                    default_action=RetentionAction.RETAIN,
                    on_supersede=RetentionAction.RETAIN,
                    on_user_delete=RetentionAction.TOMBSTONE,
                    on_policy_expire=RetentionAction.ARCHIVE,
                    tombstone_scope=TombstoneScope.CURRENT_VERSION,
                    hard_delete_scope=HardDeleteScope.NONE,
                    preserve_history=True,
                    archive_target="99-archive",
                    notes="Version history is immutable lineage data and must keep prior versions for audit.",
                ),
            ),
        )

    def rule_for(self, data_class: DataClass) -> RetentionRule:
        for rule in self.rules:
            if rule.data_class == data_class:
                return rule
        raise KeyError(f"unknown retention data class: {data_class.value}")

    def data_classes(self) -> tuple[DataClass, ...]:
        return tuple(rule.data_class for rule in self.rules)

    def user_visible_data_classes(self) -> tuple[DataClass, ...]:
        return tuple(
            rule.data_class
            for rule in self.rules
            if rule.surface in (LifecycleSurface.USER_VISIBLE, LifecycleSurface.USER_AUDITABLE)
        )

    def system_internal_data_classes(self) -> tuple[DataClass, ...]:
        return tuple(
            rule.data_class for rule in self.rules if rule.surface == LifecycleSurface.SYSTEM_INTERNAL
        )

    def history_preserving_data_classes(self) -> tuple[DataClass, ...]:
        return tuple(rule.data_class for rule in self.rules if rule.preserve_history)

    def hard_deletable_data_classes(self) -> tuple[DataClass, ...]:
        return tuple(
            rule.data_class for rule in self.rules if rule.hard_delete_scope != HardDeleteScope.NONE
        )
