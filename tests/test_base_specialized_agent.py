import unittest
from unittest.mock import MagicMock
from src.agents.base_specialized_agent import BaseSpecializedAgent

class TestBaseSpecializedAgent(unittest.TestCase):
    def setUp(self):
        self.mock_tool = MagicMock()
        self.mock_model = MagicMock()
        self.agent = BaseSpecializedAgent(
            tools=[self.mock_tool],
            model=self.mock_model,
            name="TestAgent",
            description="A test agent"
        )

    def test_init(self):
        self.assertEqual(self.agent.name, "TestAgent")
        self.assertEqual(self.agent.description, "A test agent")
        self.assertEqual(len(self.agent.tools), 1)
        self.assertEqual(self.agent.model, self.mock_model)

    def test_run(self):
        result = self.agent.run("Test task")
        self.assertEqual(result, "Performed specialized task: Test task")

    def test_step(self):
        mock_step = MagicMock()
        result = self.agent.step(mock_step)
        self.assertIsNone(result)

    def test_write_memory_to_messages(self):
        messages = self.agent.write_memory_to_messages()
        self.assertEqual(messages, [])

    def test_perform_specialized_task(self):
        result = self.agent.perform_specialized_task("Specialized task")
        self.assertEqual(result, "Performed specialized task: Specialized task")

if __name__ == '__main__':
    unittest.main()
