from __future__ import annotations

import unittest
import sys
import tempfile
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from learning_agent.runtime_controller import (
    AgentRuntimeController,
    ConversationStore,
    InMemoryRuntimeTurnStore,
    MessageCommand,
    NoKeyModelProvider,
    PromptRunner,
    RuntimeState,
    RuntimeEventStore,
    RuntimeSessionStore,
    TurnIdempotencyStore,
)
from learning_agent.runtime_persistence import VaultBackedRuntimeTurnStore
from learning_agent.runtime_shell import RuntimeEvent
from learning_agent.model_provider import ModelConfig, ModelRequest, ModelResponse, ProviderMessage, ProviderStatus, ResponseSchema


class RuntimeControllerTest(unittest.TestCase):
    def test_successful_turn_records_messages_events_intent_and_projection(self) -> None:
        store = InMemoryRuntimeTurnStore()
        controller = AgentRuntimeController(
            store=store,
            prompt_runner=PromptRunner(NoKeyModelProvider()),
        )

        result = controller.handle_message(
            MessageCommand(
                conversation_id="conv-001",
                client_message_id="client-001",
                text="我想学习 AI agent，应该先做什么？",
                lang="zh",
                view="home",
            )
        )

        self.assertEqual(result.conversation_id, "conv-001")
        self.assertEqual(result.run_status, "completed")
        self.assertEqual(result.provider_status.mode, "no-key")
        self.assertEqual(result.detected_intent.intent, "target_clarification")
        self.assertEqual(result.user_message.role, "user")
        self.assertEqual(result.user_message.client_message_id, "client-001")
        self.assertEqual(result.assistant_message.role, "assistant")
        self.assertIn("AI agent", result.assistant_message.text)
        self.assertTrue(result.workspace_projection.projection_updated)
        self.assertEqual(result.workspace_projection.snapshot.default_lang, "zh")
        self.assertEqual(result.workspace_projection.snapshot.default_view, "home")
        self.assertIn("conv-001", result.workspace_projection.signal)
        self.assertTrue(all(event_id.startswith("evt-") for event_id in result.appended_event_ids))
        self.assertEqual(
            [message.role for message in store.messages_for("conv-001")],
            ["user", "assistant"],
        )
        self.assertEqual(
            [event.event_type for event in store.events_for("conv-001")],
            [
                "message.received",
                "controller.phase_routed",
                "target_clarification.outcome",
                "prompt.run.started",
                "model.call.completed",
                "agent.reply.generated",
                "workspace.projection.updated",
            ],
        )
        self.assertEqual(
            store.events_for("conv-001")[1].payload["detected_intent"],
            "target_clarification",
        )
        self.assertEqual(store.events_for("conv-001")[2].payload["status"], "clarifying")
        self.assertEqual(store.events_for("conv-001")[0].conversation_id, "conv-001")
        self.assertEqual(
            store.events_for("conv-001")[-1].message_refs,
            (result.user_message.message_id, result.assistant_message.message_id),
        )

    def test_empty_text_is_rejected_before_a_normal_turn_is_created(self) -> None:
        store = InMemoryRuntimeTurnStore()
        controller = AgentRuntimeController(
            store=store,
            prompt_runner=PromptRunner(NoKeyModelProvider()),
        )

        with self.assertRaises(ValueError):
            controller.handle_message(
                MessageCommand(
                    conversation_id="conv-001",
                    client_message_id="client-empty",
                    text="  \n\t  ",
                    lang="en",
                    view="home",
                )
            )

        self.assertEqual(store.messages_for("conv-001"), ())
        self.assertEqual(store.events_for("conv-001"), ())

    def test_no_key_path_uses_provider_and_prompt_runner_seams(self) -> None:
        provider = NoKeyModelProvider()
        runner = PromptRunner(provider)
        controller = AgentRuntimeController(
            store=InMemoryRuntimeTurnStore(),
            prompt_runner=runner,
        )

        result = controller.handle_message(
            MessageCommand(
                conversation_id=None,
                client_message_id="client-002",
                text="What should I review next?",
                lang="en",
                view="path",
            )
        )

        self.assertEqual(provider.calls, 1)
        self.assertEqual(runner.runs, 1)
        self.assertEqual(result.provider_status.mode, "no-key")
        self.assertEqual(result.provider_status.status, "completed")
        self.assertEqual(result.workspace_projection.snapshot.default_view, "path")
        self.assertIn("No API key", result.provider_status.summary)
        self.assertEqual(provider.requests[0].config.model, "fake-no-key")
        self.assertEqual(provider.requests[0].metadata["prompt_job_type"], "review_reply")
        self.assertEqual(provider.requests[0].messages[0].role, "system")
        self.assertEqual(provider.requests[0].messages[-1].role, "user")
        self.assertTrue(provider.requests[0].messages[-1].metadata["prompt_job_input"])

    def test_target_clarification_reply_generation_returns_typed_prompt_result(self) -> None:
        provider = NoKeyModelProvider()
        controller = AgentRuntimeController(
            store=InMemoryRuntimeTurnStore(),
            prompt_runner=PromptRunner(provider),
        )

        result = controller.handle_message(
            MessageCommand(
                conversation_id="conv-target",
                client_message_id="client-target",
                text="I want to learn vector databases",
                lang="en",
                view="home",
            )
        )

        request = provider.requests[0]
        self.assertEqual(request.metadata["prompt_job_type"], "target_clarification_reply")
        self.assertEqual(request.response_schema.name, "typed_prompt_result")
        self.assertEqual(request.messages[-1].metadata["context"]["clarification_status"], "clarifying")
        self.assertEqual(result.detected_intent.intent, "target_clarification")
        self.assertEqual(result.assistant_message.metadata["prompt_result_intent"], "target_clarification")
        self.assertGreaterEqual(result.assistant_message.metadata["prompt_result_confidence"], 0.0)
        self.assertEqual(result.provider_status.mode, "no-key")
        self.assertIn("vector databases", result.assistant_message.text)

    def test_general_support_fallback_is_text_first_but_carries_provider_status(self) -> None:
        provider = NoKeyModelProvider()
        controller = AgentRuntimeController(
            store=InMemoryRuntimeTurnStore(),
            prompt_runner=PromptRunner(provider),
        )

        result = controller.handle_message(
            MessageCommand(
                conversation_id="conv-general",
                client_message_id="client-general",
                text="hello there",
                lang="en",
                view="home",
            )
        )

        request = provider.requests[0]
        self.assertEqual(result.detected_intent.intent, "general_support")
        self.assertEqual(request.metadata["prompt_job_type"], "general_support_reply")
        self.assertIsNone(request.response_schema)
        self.assertEqual(result.assistant_message.metadata["prompt_result_intent"], "general_support")
        self.assertEqual(result.provider_status.status, "completed")
        self.assertFalse(result.provider_status.degraded)
        self.assertIn("No API key", result.provider_status.summary)

    def test_fake_provider_uses_same_low_level_request_shape_as_real_provider(self) -> None:
        provider = NoKeyModelProvider()

        response = provider.generate(
            ModelRequest(
                messages=(ProviderMessage(role="user", text="What is my baseline?"),),
                config=ModelConfig(model="future-real-model", temperature=0.2),
                response_schema=ResponseSchema(
                    name="reply_payload",
                    schema={"type": "object", "properties": {"prompt_job_type": {"type": "string"}}},
                ),
                metadata={"prompt_job_type": "baseline_reply", "lang": "en", "view": "home"},
            )
        )

        self.assertEqual(response.provider_status.mode, "no-key")
        self.assertEqual(response.provider_status.status, "completed")
        self.assertIn("baseline", response.text)
        self.assertEqual(response.structured_payload["prompt_job_type"], "baseline_reply")
        self.assertEqual(response.structured_payload["schema_name"], "reply_payload")
        self.assertIsNone(response.degradation)

    def test_fake_provider_does_not_receive_or_decide_conversation_phase(self) -> None:
        provider = NoKeyModelProvider()
        controller = AgentRuntimeController(
            store=InMemoryRuntimeTurnStore(),
            prompt_runner=PromptRunner(provider),
        )

        result = controller.handle_message(
            MessageCommand(
                conversation_id="conv-provider-boundary",
                client_message_id="client-provider-boundary",
                text="Please quiz me",
                lang="en",
                view="home",
            )
        )

        request = provider.requests[0]
        self.assertEqual(result.detected_intent.intent, "checkpoint")
        self.assertEqual(request.metadata["prompt_job_type"], "checkpoint_reply")
        self.assertNotIn("intent", request.metadata)
        self.assertNotIn("phase", request.metadata)
        self.assertNotIn("policy", request.metadata)

    def test_duplicate_client_message_returns_prior_turn_without_duplicate_side_effects(self) -> None:
        provider = NoKeyModelProvider()
        runner = PromptRunner(provider)
        store = InMemoryRuntimeTurnStore()
        controller = AgentRuntimeController(
            store=store,
            prompt_runner=runner,
        )
        command = MessageCommand(
            conversation_id="conv-dup",
            client_message_id="client-dup",
            text="I want to learn agent systems",
            lang="en",
            view="home",
        )

        first = controller.handle_message(command)
        second = controller.handle_message(command)

        self.assertEqual(provider.calls, 1)
        self.assertEqual(runner.runs, 1)
        self.assertEqual(first.user_message.message_id, second.user_message.message_id)
        self.assertEqual(first.assistant_message.message_id, second.assistant_message.message_id)
        self.assertEqual(first.appended_event_ids, second.appended_event_ids)
        self.assertEqual(
            [message.role for message in store.messages_for("conv-dup")],
            ["user", "assistant"],
        )
        self.assertEqual(len(store.events_for("conv-dup")), 7)

    def test_retry_after_missing_completed_turn_record_reuses_persisted_messages_and_events(self) -> None:
        provider = NoKeyModelProvider()
        runner = PromptRunner(provider)
        store = InMemoryRuntimeTurnStore()
        controller = AgentRuntimeController(
            store=store,
            prompt_runner=runner,
        )
        command = MessageCommand(
            conversation_id="conv-retry",
            client_message_id="client-retry",
            text="I want to learn agent systems",
            lang="en",
            view="home",
        )
        first = controller.handle_message(command)
        store._turns.clear()

        second = controller.handle_message(command)

        self.assertEqual(first.user_message.message_id, second.user_message.message_id)
        self.assertEqual(first.assistant_message.message_id, second.assistant_message.message_id)
        self.assertEqual(first.appended_event_ids, second.appended_event_ids)
        self.assertEqual(
            [message.role for message in store.messages_for("conv-retry")],
            ["user", "assistant"],
        )
        self.assertEqual(len(store.events_for("conv-retry")), 7)

    def test_target_clarification_phase_treats_followup_as_answer_and_converges(self) -> None:
        provider = NoKeyModelProvider()
        store = InMemoryRuntimeTurnStore()
        controller = AgentRuntimeController(
            store=store,
            prompt_runner=PromptRunner(provider),
        )

        controller.handle_message(
            MessageCommand(
                conversation_id="conv-clarify",
                client_message_id="client-clarify-1",
                text="I want to learn AI",
                lang="en",
                view="home",
            )
        )
        result = controller.handle_message(
            MessageCommand(
                conversation_id="conv-clarify",
                client_message_id="client-clarify-2",
                text="I want to build a small RAG agent for my notes",
                lang="en",
                view="home",
            )
        )

        self.assertEqual(result.detected_intent.intent, "target_clarification")
        self.assertEqual(store.runtime_state_for("conv-clarify").phase, "baseline")
        self.assertEqual(result.assistant_message.metadata["clarification_status"], "stable")
        self.assertEqual(result.assistant_message.metadata["stable_target"], "I want to build a small RAG agent for my notes")
        self.assertEqual(provider.requests[-1].metadata["prompt_job_type"], "target_clarification_reply")
        outcome = [event for event in store.events_for("conv-clarify") if event.event_type == "target_clarification.outcome"][-1]
        self.assertEqual(outcome.payload["status"], "stable")
        self.assertEqual(outcome.payload["phase_after"], "baseline")

    def test_target_clarification_candidate_fallback_uses_policy_round_cap(self) -> None:
        provider = NoKeyModelProvider()
        store = InMemoryRuntimeTurnStore()
        controller = AgentRuntimeController(
            store=store,
            prompt_runner=PromptRunner(provider),
        )

        controller.handle_message(
            MessageCommand(
                conversation_id="conv-fallback",
                client_message_id="client-fallback-0",
                text="I want to learn AI",
                lang="en",
                view="home",
            )
        )
        for index in range(1, 6):
            result = controller.handle_message(
                MessageCommand(
                    conversation_id="conv-fallback",
                    client_message_id=f"client-fallback-{index}",
                    text="still broad",
                    lang="en",
                    view="home",
                )
            )

        state = store.runtime_state_for("conv-fallback")
        self.assertEqual(state.phase, "target_clarification")
        self.assertEqual(result.assistant_message.metadata["clarification_status"], "candidate_fallback")
        self.assertEqual(result.assistant_message.metadata["clarification_rounds_used"], 5)
        self.assertEqual(len(result.assistant_message.metadata["candidate_targets"]), 3)
        self.assertIsNotNone(result.assistant_message.metadata["recommended_target"])
        self.assertEqual(provider.requests[-1].metadata["prompt_job_type"], "candidate_target_explanation")
        outcome = [event for event in store.events_for("conv-fallback") if event.event_type == "target_clarification.outcome"][-1]
        self.assertEqual(outcome.payload["max_rounds"], 5)
        self.assertEqual(outcome.payload["status"], "candidate_fallback")

    def test_conversation_session_message_and_event_identities_are_separate(self) -> None:
        store = InMemoryRuntimeTurnStore()
        controller = AgentRuntimeController(
            store=store,
            prompt_runner=PromptRunner(NoKeyModelProvider()),
        )

        result = controller.handle_message(
            MessageCommand(
                conversation_id="conv-identity",
                client_message_id="client-identity",
                text="What should I review next?",
                lang="en",
                view="history",
            )
        )
        events = store.events_for("conv-identity")

        self.assertIsInstance(store, ConversationStore)
        self.assertIsInstance(store, RuntimeEventStore)
        self.assertIsInstance(store, RuntimeSessionStore)
        self.assertIsInstance(store, TurnIdempotencyStore)
        self.assertEqual(result.conversation_id, "conv-identity")
        self.assertNotEqual(events[0].session_id, result.conversation_id)
        self.assertTrue(events[0].session_id.startswith("session-"))
        self.assertEqual(events[0].conversation_id, result.conversation_id)
        self.assertEqual(events[0].message_refs, (result.user_message.message_id,))
        self.assertEqual(events[-1].message_refs, (result.user_message.message_id, result.assistant_message.message_id))
        self.assertEqual(
            [message.message_id for message in store.messages_for("conv-identity")],
            [result.user_message.message_id, result.assistant_message.message_id],
        )
        self.assertNotIn(events[0].event_id, {result.user_message.message_id, result.assistant_message.message_id})

    def test_read_workspace_preserves_failed_provider_status_from_events(self) -> None:
        store = InMemoryRuntimeTurnStore()
        controller = AgentRuntimeController(
            store=store,
            prompt_runner=PromptRunner(NoKeyModelProvider()),
        )
        conversation = store.get_or_create_conversation("conv-failed-read", datetime.now(timezone.utc))
        store.append_event(
            conversation.conversation_id,
            RuntimeEvent(
                event_id="evt-failed-provider",
                occurred_at=datetime.now(timezone.utc),
                event_type="model.call.failed",
                severity="error",
                actor="runtime-controller",
                title="Model call failed",
                summary="Provider failed.",
                conversation_id=conversation.conversation_id,
                payload={"provider_mode": "test-failed"},
            ),
        )

        result = controller.read_workspace(conversation_id="conv-failed-read", lang="en", view="home")

        self.assertEqual(result.provider_status.mode, "test-failed")
        self.assertEqual(result.provider_status.status, "failed")
        self.assertTrue(result.provider_status.degraded)
        self.assertEqual(result.workspace_projection.snapshot.runtime_status.provider_status, "failed")

    def test_provider_failure_preserves_user_message_and_generates_fallback_turn(self) -> None:
        store = InMemoryRuntimeTurnStore()
        controller = AgentRuntimeController(
            store=store,
            prompt_runner=PromptRunner(_FailingProvider()),
        )

        result = controller.handle_message(
            MessageCommand(
                conversation_id="conv-provider-failure",
                client_message_id="client-provider-failure",
                text="I want to learn vector search",
                lang="en",
                view="home",
            )
        )

        self.assertEqual(result.run_status, "degraded")
        self.assertTrue(result.provider_status.degraded)
        self.assertEqual(result.provider_status.status, "failed")
        self.assertEqual(result.user_message.text, "I want to learn vector search")
        self.assertIn("message was saved", result.assistant_message.text)
        self.assertTrue(result.assistant_message.metadata["fallback_generated"])
        self.assertEqual(
            [message.role for message in store.messages_for("conv-provider-failure")],
            ["user", "assistant"],
        )
        event_types = [event.event_type for event in store.events_for("conv-provider-failure")]
        self.assertIn("model.call.failed", event_types)
        self.assertIn("agent.reply.fallback_generated", event_types)
        failed_event = [event for event in store.events_for("conv-provider-failure") if event.event_type == "model.call.failed"][0]
        self.assertEqual(failed_event.severity, "error")
        self.assertEqual(failed_event.payload["failure_kind"], "provider_failure")
        self.assertEqual(result.workspace_projection.snapshot.runtime_status.provider_status, "failed")
        self.assertTrue(result.workspace_projection.snapshot.runtime_status.degraded)

    def test_parse_failure_preserves_user_message_and_generates_fallback_turn(self) -> None:
        store = InMemoryRuntimeTurnStore()
        controller = AgentRuntimeController(
            store=store,
            prompt_runner=PromptRunner(_InvalidStructuredProvider()),
        )

        result = controller.handle_message(
            MessageCommand(
                conversation_id="conv-parse-failure",
                client_message_id="client-parse-failure",
                text="I want to learn graph RAG",
                lang="en",
                view="home",
            )
        )

        self.assertEqual(result.run_status, "degraded")
        self.assertEqual(result.provider_status.status, "degraded")
        self.assertIn("message was saved", result.assistant_message.text)
        self.assertEqual(
            [message.role for message in store.messages_for("conv-parse-failure")],
            ["user", "assistant"],
        )
        event_types = [event.event_type for event in store.events_for("conv-parse-failure")]
        self.assertIn("model.call.failed", event_types)
        self.assertIn("agent.reply.fallback_generated", event_types)
        failed_event = [event for event in store.events_for("conv-parse-failure") if event.event_type == "model.call.failed"][0]
        self.assertEqual(failed_event.payload["failure_kind"], "parse_failure")

    def test_vault_backed_store_persists_messages_events_and_runtime_state_across_restart(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            store = VaultBackedRuntimeTurnStore(Path(tmpdir))
            controller = AgentRuntimeController(
                store=store,
                prompt_runner=PromptRunner(NoKeyModelProvider()),
            )

            first = controller.handle_message(
                MessageCommand(
                    conversation_id="conv-vault",
                    client_message_id="client-vault-1",
                    text="I want to learn graph RAG",
                    lang="en",
                    view="home",
                )
            )
            current_state = store.runtime_state_for("conv-vault")
            store.save_runtime_state(
                RuntimeState(
                    conversation_id="conv-vault",
                    phase="baseline",
                    vague_target="I want to learn graph RAG",
                    clarification_rounds=current_state.clarification_rounds,
                    stable_target="I want to learn graph RAG",
                    candidate_targets=current_state.candidate_targets,
                    recommended_target=current_state.recommended_target,
                    metadata={"projection": "restored"},
                )
            )

            reloaded_store = VaultBackedRuntimeTurnStore(Path(tmpdir))
            reloaded_controller = AgentRuntimeController(
                store=reloaded_store,
                prompt_runner=PromptRunner(NoKeyModelProvider()),
            )
            workspace = reloaded_controller.read_workspace(
                conversation_id="conv-vault",
                lang="en",
                view="home",
            )

            self.assertEqual(
                [message.role for message in reloaded_store.messages_for("conv-vault")],
                ["user", "assistant"],
            )
            self.assertGreaterEqual(len(reloaded_store.events_for("conv-vault")), 7)
            self.assertEqual(workspace.conversation_id, "conv-vault")
            self.assertEqual(workspace.messages[0].message_id, first.user_message.message_id)
            self.assertEqual(workspace.runtime_status, "active")
            self.assertEqual(workspace.workspace_projection.snapshot.runtime_status.conversation_id, "conv-vault")
            self.assertEqual(workspace.workspace_projection.snapshot.default_view, "home")
            self.assertEqual(reloaded_store.runtime_state_for("conv-vault").phase, "baseline")


class _FailingProvider:
    def generate(self, request: ModelRequest) -> ModelResponse:
        raise RuntimeError("synthetic provider outage")


class _InvalidStructuredProvider:
    def generate(self, request: ModelRequest) -> ModelResponse:
        return ModelResponse(
            text="This text should not become the assistant reply.",
            provider_status=ProviderStatus(
                mode="test-invalid-structured",
                status="completed",
                summary="Synthetic invalid structured response.",
            ),
            structured_payload={"intent": "target_clarification"},
        )


if __name__ == "__main__":
    unittest.main()
