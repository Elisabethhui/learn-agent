from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal, Sequence

from .runtime_policy import LEARNING_RUNTIME_POLICY, CheckpointAssessment
from .target_intake import BaselineVector, ClarificationRound, TargetClarifier, TargetClarificationResult


FIVE_STAGE_CURRICULUM = ("Foundation", "Core", "Application", "Reinforcement", "Review")
NO_SOURCE_FALLBACK_ORDER = ("local knowledge base", "curated materials", "internet search")
TargetRevisionMode = Literal["refine", "branch", "replace"]
CurriculumVersionState = Literal["active", "branched", "superseded"]
TargetRevisionStatus = Literal["clarifying", "committed"]
CurriculumLifecycleState = Literal["draft", "active", "paused", "completed", "abandoned", "archived"]
CurriculumStageStatus = Literal["completed", "current", "upcoming"]
CheckpointExecutionStatus = Literal["passed", "scheduled", "remediation_required", "rolled_back"]
ReviewExecutionStatus = Literal["completed", "lightweight", "queued"]
RemediationExecutionStatus = Literal["idle", "required", "in_progress", "complete"]


@dataclass(frozen=True)
class CurriculumStage:
    name: str
    order: int
    objective: str
    rule_first_focus: str
    llm_fill_slots: tuple[str, ...]


@dataclass(frozen=True)
class StagePlan:
    stage_name: str
    order: int
    objective: str
    rule_first_focus: str
    llm_fill_slots: tuple[str, ...]
    entry_stage: bool = False


@dataclass(frozen=True)
class CheckpointPlan:
    checkpoint_id: str
    stage_name: str
    pass_criteria: tuple[str, ...]
    pass_thresholds: tuple[float, ...]
    remediation_before_rollback: bool
    rollback_order: str
    remediation_steps: tuple[str, ...]


@dataclass(frozen=True)
class ReviewPlan:
    review_probe_id: str
    stage_name: str
    cadence_days: int
    cadence: str
    scope: str
    max_prompts: int
    feedback_mode: str
    full_retest: bool


@dataclass(frozen=True)
class AdjustmentRule:
    name: str
    trigger: str
    action: str


@dataclass(frozen=True)
class NoSourceFallbackPlan:
    order: tuple[str, ...]
    primary_choice: str
    rationale: str


@dataclass(frozen=True)
class CurriculumPlan:
    target_id: str
    baseline_id: str
    entry_stage: str
    stage_plans: tuple[StagePlan, ...]
    checkpoint_plans: tuple[CheckpointPlan, ...]
    review_plans: tuple[ReviewPlan, ...]
    adjustment_rules: tuple[AdjustmentRule, ...]
    no_source_fallback: NoSourceFallbackPlan


@dataclass(frozen=True)
class CurriculumLifecycleEvent:
    event_type: str
    trigger: str
    preconditions: tuple[str, ...] = ()
    guard_conditions: tuple[str, ...] = ()
    side_effects: tuple[str, ...] = ()
    failure_mode: str = ""


@dataclass(frozen=True)
class CurriculumLifecycleTransition:
    curriculum_id: str
    previous_state: CurriculumLifecycleState
    current_state: CurriculumLifecycleState
    event: CurriculumLifecycleEvent
    history: tuple[CurriculumLifecycleEvent, ...]


@dataclass
class CurriculumLifecycleRecord:
    curriculum_id: str
    state: CurriculumLifecycleState = "draft"
    history: tuple[CurriculumLifecycleEvent, ...] = ()


@dataclass(frozen=True)
class CheckpointExecution:
    next_action: str
    requires_remediation: bool
    rollback_allowed: bool
    rollback_order: str


@dataclass(frozen=True)
class ReviewProbeExecution:
    question_count: int
    feedback_mode: str
    full_retest: bool
    scope: str


@dataclass(frozen=True)
class CurriculumStageExecution:
    stage_name: str
    order: int
    stage_status: CurriculumStageStatus
    checkpoint_plan: CheckpointPlan
    checkpoint_execution: CheckpointExecution
    checkpoint_status: CheckpointExecutionStatus
    review_plan: ReviewPlan
    review_execution: ReviewProbeExecution
    review_status: ReviewExecutionStatus
    remediation_status: RemediationExecutionStatus


@dataclass(frozen=True)
class CurriculumExecutionSnapshot:
    target_id: str
    baseline_id: str
    current_stage: str
    stage_progression: tuple[CurriculumStageExecution, ...]
    checkpoint_list: tuple[CurriculumStageExecution, ...]
    review_status: str
    remediation_status: str
    curriculum_progression: str


@dataclass(frozen=True)
class VersionedReviewItem:
    review_plan: ReviewPlan
    priority: int
    origin_version_id: str
    retained_from_version_id: str | None = None
    retention_reason: str | None = None


@dataclass(frozen=True)
class CurriculumVersionStateChange:
    version_id: str
    state: CurriculumVersionState
    reason: str


@dataclass(frozen=True)
class CurriculumVersion:
    curriculum_id: str
    version_number: int
    version_id: str
    target_id: str
    baseline: BaselineVector
    revision_mode: TargetRevisionMode | None
    parent_version_id: str | None
    status: CurriculumVersionState
    plan: CurriculumPlan
    review_items: tuple[VersionedReviewItem, ...]


@dataclass(frozen=True)
class TargetRevisionResult:
    mode: TargetRevisionMode
    status: TargetRevisionStatus
    clarification_result: TargetClarificationResult | None
    preserved_versions: tuple[CurriculumVersion, ...]
    retained_review_items: tuple[VersionedReviewItem, ...]
    state_changes: tuple[CurriculumVersionStateChange, ...]
    new_version: CurriculumVersion | None
    follow_up_action: str


class CurriculumOrchestrator:
    def stage_catalog(self) -> tuple[CurriculumStage, ...]:
        return (
            CurriculumStage(
                name="Foundation",
                order=1,
                objective="cover prerequisites and stabilize the learner's starting point",
                rule_first_focus="prerequisite coverage and explicit scaffolding",
                llm_fill_slots=("worked examples", "mistake patterns", "starter prompts"),
            ),
            CurriculumStage(
                name="Core",
                order=2,
                objective="build the central concepts and core procedures",
                rule_first_focus="core concept consolidation",
                llm_fill_slots=("concept prompts", "guided practice", "explanations"),
            ),
            CurriculumStage(
                name="Application",
                order=3,
                objective="transfer the target into novel or slightly altered contexts",
                rule_first_focus="application readiness and transfer",
                llm_fill_slots=("transfer tasks", "contrast cases", "scenario prompts"),
            ),
            CurriculumStage(
                name="Reinforcement",
                order=4,
                objective="stabilize recall, reduce errors, and strengthen automaticity",
                rule_first_focus="error correction and spaced reinforcement",
                llm_fill_slots=("retrieval prompts", "error drills", "spacing hints"),
            ),
            CurriculumStage(
                name="Review",
                order=5,
                objective="maintain the target with lightweight review and retention checks",
                rule_first_focus="maintenance and low-cost review probes",
                llm_fill_slots=("review probe", "quick recall prompt", "next-step cue"),
            ),
        )

    def build_plan(
        self,
        *,
        target_id: str,
        baseline: BaselineVector,
        source_material_available: bool,
    ) -> CurriculumPlan:
        catalog = self.stage_catalog()
        entry_stage = self._entry_stage_from_baseline(baseline)

        stage_plans = tuple(
            StagePlan(
                stage_name=stage.name,
                order=stage.order,
                objective=stage.objective,
                rule_first_focus=stage.rule_first_focus,
                llm_fill_slots=stage.llm_fill_slots,
                entry_stage=stage.name == entry_stage,
            )
            for stage in catalog
        )

        checkpoint_plans = tuple(
            CheckpointPlan(
                checkpoint_id=f"{target_id.lower()}-checkpoint-{stage.order}",
                stage_name=stage.name,
                pass_criteria=("coverage", "understanding", "application"),
                pass_thresholds=(
                    LEARNING_RUNTIME_POLICY.checkpoint.coverage_threshold,
                    LEARNING_RUNTIME_POLICY.checkpoint.understanding_threshold,
                    LEARNING_RUNTIME_POLICY.checkpoint.application_threshold,
                ),
                remediation_before_rollback=True,
                rollback_order=LEARNING_RUNTIME_POLICY.checkpoint.rollback_order,
                remediation_steps=(
                    "identify the gap",
                    "run remediation before rollback",
                    "retry the checkpoint",
                ),
            )
            for stage in catalog
        )

        review_plans = tuple(
            ReviewPlan(
                review_probe_id=f"{target_id.lower()}-review-{stage.order}",
                stage_name=stage.name,
                cadence_days=LEARNING_RUNTIME_POLICY.review_cadence_days_for_stage(stage.name),
                cadence=self._review_cadence_for_stage(stage.name, baseline),
                scope="lightweight review probe",
                max_prompts=LEARNING_RUNTIME_POLICY.review.max_prompts,
                feedback_mode=LEARNING_RUNTIME_POLICY.review.feedback_mode,
                full_retest=LEARNING_RUNTIME_POLICY.review.full_retest,
            )
            for stage in catalog
        )

        adjustment_rules = (
            AdjustmentRule(
                name="remediation-before-rollback",
                trigger="checkpoint failure",
                action="run remediation before allowing rollback",
            ),
            AdjustmentRule(
                name="lightweight-review-probe",
                trigger="review scheduling",
                action="keep the probe to one short prompt with immediate feedback",
            ),
            AdjustmentRule(
                name="rule-first-skeleton",
                trigger="plan generation",
                action="let rules define the shape and let the LLM fill examples and phrasing",
            ),
            AdjustmentRule(
                name="no-source-fallback",
                trigger="no source material available",
                action="use local knowledge base, then curated materials, then internet search",
            ),
        )

        no_source_fallback = NoSourceFallbackPlan(
            order=NO_SOURCE_FALLBACK_ORDER,
            primary_choice=NO_SOURCE_FALLBACK_ORDER[0],
            rationale="Prefer local knowledge base first, then curated materials, then internet search when no source material is present.",
        )

        return CurriculumPlan(
            target_id=target_id,
            baseline_id=baseline.baseline_id,
            entry_stage=entry_stage,
            stage_plans=stage_plans,
            checkpoint_plans=checkpoint_plans,
            review_plans=review_plans,
            adjustment_rules=adjustment_rules,
            no_source_fallback=no_source_fallback,
        )

    def build_execution_snapshot(
        self,
        plan: CurriculumPlan,
        *,
        current_stage: str | None = None,
        checkpoint_failure_stage: str | None = None,
    ) -> CurriculumExecutionSnapshot:
        loop = CheckpointLoop()
        current_stage_name = current_stage or plan.entry_stage
        current_stage_order = self._stage_order(current_stage_name)

        stage_progression = tuple(
            self._build_stage_execution(
                stage_plan=stage_plan,
                checkpoint_plan=checkpoint_plan,
                review_plan=review_plan,
                current_stage_order=current_stage_order,
                checkpoint_failure_stage=checkpoint_failure_stage,
                loop=loop,
            )
            for stage_plan, checkpoint_plan, review_plan in zip(
                plan.stage_plans,
                plan.checkpoint_plans,
                plan.review_plans,
            )
        )
        completed_stages = sum(stage.stage_status == "completed" for stage in stage_progression)
        current_stages = sum(stage.stage_status == "current" for stage in stage_progression)
        upcoming_stages = sum(stage.stage_status == "upcoming" for stage in stage_progression)

        current_stage_execution = next((stage for stage in stage_progression if stage.stage_status == "current"), stage_progression[0])
        review_status = (
            f"{current_stage_execution.review_status} probe; {current_stage_execution.review_execution.question_count} prompt"
            if current_stage_execution.review_execution.question_count == 1
            else f"{current_stage_execution.review_status} probe; {current_stage_execution.review_execution.question_count} prompts"
        )
        failed_stage_execution = next(
            (stage for stage in stage_progression if stage.checkpoint_status == "remediation_required"),
            None,
        )
        remediation_status = (
            "remediation required before rollback"
            if failed_stage_execution is not None
            else "idle; rollback remains deferred until a checkpoint fails"
        )

        return CurriculumExecutionSnapshot(
            target_id=plan.target_id,
            baseline_id=plan.baseline_id,
            current_stage=current_stage_execution.stage_name,
            stage_progression=stage_progression,
            checkpoint_list=stage_progression,
            review_status=review_status,
            remediation_status=remediation_status,
            curriculum_progression=(
                f"{completed_stages} completed / {current_stages} current / {upcoming_stages} upcoming"
            ),
        )

    def _entry_stage_from_baseline(self, baseline: BaselineVector) -> str:
        start_stage = baseline.curriculum_placement.start_stage.lower()
        if "foundation-core boundary" in start_stage:
            return "Foundation"
        if "foundation" in start_stage:
            return "Foundation"
        if "application" in start_stage:
            return "Application"
        return "Core"

    def _review_cadence_for_stage(self, stage_name: str, _baseline: BaselineVector) -> str:
        return LEARNING_RUNTIME_POLICY.review_cadence_label_for_stage(stage_name)

    def _build_stage_execution(
        self,
        *,
        stage_plan: StagePlan,
        checkpoint_plan: CheckpointPlan,
        review_plan: ReviewPlan,
        current_stage_order: int,
        checkpoint_failure_stage: str | None,
        loop: "CheckpointLoop",
    ) -> CurriculumStageExecution:
        if stage_plan.order < current_stage_order:
            stage_status: CurriculumStageStatus = "completed"
        elif stage_plan.order == current_stage_order:
            stage_status = "current"
        else:
            stage_status = "upcoming"

        checkpoint_failed = checkpoint_failure_stage == stage_plan.stage_name
        if checkpoint_failed:
            checkpoint_execution = loop.evaluate_checkpoint(checkpoint_plan, passed=False)
        elif stage_status == "completed":
            checkpoint_execution = loop.evaluate_checkpoint(checkpoint_plan, passed=True)
        else:
            checkpoint_execution = CheckpointExecution(
                next_action="scheduled",
                requires_remediation=False,
                rollback_allowed=False,
                rollback_order=checkpoint_plan.rollback_order,
            )
        checkpoint_status: CheckpointExecutionStatus
        if checkpoint_failed:
            checkpoint_status = "remediation_required"
        elif stage_status == "completed":
            checkpoint_status = "passed"
        else:
            checkpoint_status = "scheduled"

        review_execution = loop.build_review_probe(review_plan)
        review_status: ReviewExecutionStatus
        if stage_status == "completed":
            review_status = "completed"
        elif stage_status == "current":
            review_status = "lightweight"
        else:
            review_status = "queued"

        remediation_status: RemediationExecutionStatus
        if checkpoint_failed:
            remediation_status = "required"
        elif stage_status == "current":
            remediation_status = "idle"
        else:
            remediation_status = "idle"

        return CurriculumStageExecution(
            stage_name=stage_plan.stage_name,
            order=stage_plan.order,
            stage_status=stage_status,
            checkpoint_plan=checkpoint_plan,
            checkpoint_execution=checkpoint_execution,
            checkpoint_status=checkpoint_status,
            review_plan=review_plan,
            review_execution=review_execution,
            review_status=review_status,
            remediation_status=remediation_status,
        )

    @staticmethod
    def _stage_order(stage_name: str) -> int:
        try:
            return FIVE_STAGE_CURRICULUM.index(stage_name) + 1
        except ValueError as error:
            raise KeyError(f"unknown curriculum stage: {stage_name}") from error


class CurriculumLifecycleStateMachine:
    def __init__(self) -> None:
        self._records: dict[str, CurriculumLifecycleRecord] = {}

    def transition(
        self,
        curriculum_id: str,
        event: CurriculumLifecycleEvent,
    ) -> CurriculumLifecycleTransition:
        record = self._records.setdefault(curriculum_id, CurriculumLifecycleRecord(curriculum_id=curriculum_id))
        previous_state = record.state
        next_state = self._next_state(previous_state, event)
        updated_history = (*record.history, event)
        self._records[curriculum_id] = CurriculumLifecycleRecord(
            curriculum_id=curriculum_id,
            state=next_state,
            history=updated_history,
        )
        return CurriculumLifecycleTransition(
            curriculum_id=curriculum_id,
            previous_state=previous_state,
            current_state=next_state,
            event=event,
            history=updated_history,
        )

    def current_state(self, curriculum_id: str) -> CurriculumLifecycleState:
        return self._records.setdefault(curriculum_id, CurriculumLifecycleRecord(curriculum_id=curriculum_id)).state

    def history(self, curriculum_id: str) -> tuple[CurriculumLifecycleEvent, ...]:
        return self._records.setdefault(curriculum_id, CurriculumLifecycleRecord(curriculum_id=curriculum_id)).history

    def _next_state(
        self,
        previous_state: CurriculumLifecycleState,
        event: CurriculumLifecycleEvent,
    ) -> CurriculumLifecycleState:
        transition_map: dict[CurriculumLifecycleState, dict[str, CurriculumLifecycleState]] = {
            "draft": {"approve": "active"},
            "active": {"pause": "paused", "complete": "completed", "abandon": "abandoned"},
            "paused": {"resume": "active", "abandon": "abandoned"},
            "completed": {"archive": "archived"},
            "abandoned": {"archive": "archived"},
            "archived": {},
        }
        valid_transitions = transition_map.get(previous_state, {})
        try:
            return valid_transitions[event.event_type]
        except KeyError as error:
            raise ValueError(f"invalid curriculum transition: {previous_state} -> {event.event_type}") from error


class TargetRevisionHandler:
    def __init__(
        self,
        *,
        orchestrator: CurriculumOrchestrator | None = None,
        clarifier: TargetClarifier | None = None,
    ) -> None:
        self.orchestrator = orchestrator or CurriculumOrchestrator()
        self.clarifier = clarifier or TargetClarifier()

    def build_initial_version(
        self,
        *,
        curriculum_id: str,
        target_id: str,
        baseline: BaselineVector,
        source_material_available: bool,
    ) -> CurriculumVersion:
        plan = self.orchestrator.build_plan(
            target_id=target_id,
            baseline=baseline,
            source_material_available=source_material_available,
        )
        version_id = self._version_id(curriculum_id, 1)
        review_items = self._build_review_queue(
            review_plans=plan.review_plans,
            version_id=version_id,
            retained_items=(),
            mode=None,
        )
        return CurriculumVersion(
            curriculum_id=curriculum_id,
            version_number=1,
            version_id=version_id,
            target_id=target_id,
            baseline=baseline,
            revision_mode=None,
            parent_version_id=None,
            status="active",
            plan=plan,
            review_items=review_items,
        )

    def revise(
        self,
        current_version: CurriculumVersion,
        *,
        mode: TargetRevisionMode,
        proposed_target: str,
        clarification_rounds: Sequence[ClarificationRound] = (),
        source_material_available: bool,
    ) -> TargetRevisionResult:
        clarification_result = self.clarifier.resolve(proposed_target, clarification_rounds)
        preserved_versions = (current_version,)
        retained_review_items = self._demote_review_items(current_version.review_items, mode, current_version.version_id)

        if clarification_result.status != "stable" or clarification_result.stable_target is None:
            return TargetRevisionResult(
                mode=mode,
                status="clarifying",
                clarification_result=clarification_result,
                preserved_versions=preserved_versions,
                retained_review_items=retained_review_items,
                state_changes=(
                    CurriculumVersionStateChange(
                        version_id=current_version.version_id,
                        state="active",
                        reason="target revision paused until the new target is clarified",
                    ),
                ),
                new_version=None,
                follow_up_action="re-enter clarification on the new target before committing a new curriculum version",
            )

        new_plan = self.orchestrator.build_plan(
            target_id=clarification_result.stable_target,
            baseline=current_version.baseline,
            source_material_available=source_material_available,
        )
        new_version_number = current_version.version_number + 1
        new_version_id = self._version_id(current_version.curriculum_id, new_version_number)
        new_review_items = self._build_review_queue(
            review_plans=new_plan.review_plans,
            version_id=new_version_id,
            retained_items=retained_review_items,
            mode=mode,
        )
        new_version = CurriculumVersion(
            curriculum_id=current_version.curriculum_id,
            version_number=new_version_number,
            version_id=new_version_id,
            target_id=clarification_result.stable_target,
            baseline=current_version.baseline,
            revision_mode=mode,
            parent_version_id=current_version.version_id,
            status="active",
            plan=new_plan,
            review_items=new_review_items,
        )
        previous_state = "branched" if mode == "branch" else "superseded"
        return TargetRevisionResult(
            mode=mode,
            status="committed",
            clarification_result=clarification_result,
            preserved_versions=preserved_versions,
            retained_review_items=retained_review_items,
            state_changes=(
                CurriculumVersionStateChange(
                    version_id=current_version.version_id,
                    state=previous_state,
                    reason=self._revision_reason(mode),
                ),
                CurriculumVersionStateChange(
                    version_id=new_version.version_id,
                    state="active",
                    reason="new curriculum version created after target revision",
                ),
            ),
            new_version=new_version,
            follow_up_action=self._follow_up_action(mode),
        )

    def _build_review_queue(
        self,
        *,
        review_plans: Sequence[ReviewPlan],
        version_id: str,
        retained_items: Sequence[VersionedReviewItem],
        mode: TargetRevisionMode | None,
    ) -> tuple[VersionedReviewItem, ...]:
        active_items = tuple(
            VersionedReviewItem(
                review_plan=review_plan,
                priority=self._review_priority(review_plan.stage_name),
                origin_version_id=version_id,
            )
            for review_plan in review_plans
        )
        carried_items = tuple(retained_items)
        if mode is not None and carried_items:
            carried_items = tuple(
                replace(
                    item,
                    origin_version_id=version_id,
                    priority=max(1, item.priority - self._priority_penalty(mode)),
                    retained_from_version_id=item.origin_version_id,
                    retention_reason=self._retention_reason(mode),
                )
                for item in carried_items
            )

        combined = (*active_items, *carried_items)
        return tuple(
            sorted(
                combined,
                key=lambda item: (-item.priority, item.retained_from_version_id is not None, item.review_plan.stage_name),
            )
        )

    def _demote_review_items(
        self,
        review_items: Sequence[VersionedReviewItem],
        mode: TargetRevisionMode,
        version_id: str,
    ) -> tuple[VersionedReviewItem, ...]:
        if not review_items:
            return ()

        penalty = self._priority_penalty(mode)
        return tuple(
            replace(
                item,
                origin_version_id=version_id,
                priority=max(1, item.priority - penalty),
                retained_from_version_id=item.origin_version_id,
                retention_reason=self._retention_reason(mode),
            )
            for item in review_items
        )

    def _priority_penalty(self, mode: TargetRevisionMode) -> int:
        if mode == "refine":
            return 10
        if mode == "branch":
            return 20
        return 30

    def _review_priority(self, stage_name: str) -> int:
        stage_order_map = {name: order for order, name in enumerate(FIVE_STAGE_CURRICULUM, start=1)}
        stage_order = stage_order_map.get(stage_name, len(FIVE_STAGE_CURRICULUM))
        return (len(FIVE_STAGE_CURRICULUM) - stage_order + 1) * 10

    def _retention_reason(self, mode: TargetRevisionMode) -> str:
        if mode == "refine":
            return "retained after a refine revision"
        if mode == "branch":
            return "retained as a lower-priority branch review item"
        return "retained after replacing the old target"

    def _revision_reason(self, mode: TargetRevisionMode) -> str:
        if mode == "refine":
            return "refine keeps the old line of work as history while tightening the target"
        if mode == "branch":
            return "branch keeps the previous curriculum active alongside the new direction"
        return "replace supersedes the old curriculum line while preserving history"

    def _follow_up_action(self, mode: TargetRevisionMode) -> str:
        if mode == "refine":
            return "commit the refined curriculum version and keep the prior version in history"
        if mode == "branch":
            return "keep both curriculum versions available and continue the new branch"
        return "retire the old active path and move forward with the replacement version"

    def _version_id(self, curriculum_id: str, version_number: int) -> str:
        return f"{curriculum_id}-v{version_number}"


class CheckpointLoop:
    def evaluate_checkpoint(self, checkpoint_plan: CheckpointPlan, *, passed: bool) -> CheckpointExecution:
        if passed:
            return CheckpointExecution(
                next_action="advance-stage",
                requires_remediation=False,
                rollback_allowed=False,
                rollback_order=checkpoint_plan.rollback_order,
            )

        return CheckpointExecution(
            next_action="remediation",
            requires_remediation=True,
            rollback_allowed=False,
            rollback_order=checkpoint_plan.rollback_order,
        )

    def checkpoint_passes(self, checkpoint_plan: CheckpointPlan, assessment: CheckpointAssessment) -> bool:
        required = dict(zip(checkpoint_plan.pass_criteria, checkpoint_plan.pass_thresholds))
        return (
            assessment.coverage >= required["coverage"]
            and assessment.understanding >= required["understanding"]
            and assessment.application >= required["application"]
        )

    def build_review_probe(self, review_plan: ReviewPlan) -> ReviewProbeExecution:
        return ReviewProbeExecution(
            question_count=review_plan.max_prompts,
            feedback_mode=review_plan.feedback_mode,
            full_retest=review_plan.full_retest,
            scope=review_plan.scope,
        )

    def review_probe_is_lightweight(self, review_plan: ReviewPlan) -> bool:
        probe = self.build_review_probe(review_plan)
        return probe.question_count == 1 and probe.feedback_mode == "immediate" and not probe.full_retest
