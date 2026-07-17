from __future__ import annotations

import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from learning_agent.runtime_controller import (
    AgentRuntimeController,
    InMemoryRuntimeTurnStore,
    MessageCommand,
    NoKeyModelProvider,
    PromptRunner,
)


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
        self.assertEqual(
            [message.role for message in store.messages_for("conv-001")],
            ["user", "assistant"],
        )
        self.assertEqual(
            [event.event_type for event in store.events_for("conv-001")],
            [
                "message.received",
                "controller.intent_detected",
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
        self.assertEqual(result.workspace_projection.snapshot.default_view, "path")
        self.assertIn("No API key", result.provider_status.summary)


if __name__ == "__main__":
    unittest.main()
