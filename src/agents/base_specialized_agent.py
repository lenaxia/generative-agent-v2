from typing import List, Dict, Optional
from smolagents_interfaces import BaseAgent, SpecializedAgent, Tool, Model
from smolagents.memory import ActionStep, Memory

class BaseSpecializedAgent(BaseAgent, SpecializedAgent):
    """
    A base class for specialized agents that combines functionality from BaseAgent and SpecializedAgent.
    """

    def __init__(self, tools: List[Tool], model: Model, name: str, description: str):
        """
        Initialize the BaseSpecializedAgent.

        Args:
            tools (List[Tool]): List of tools available to the agent.
            model (Model): The language model used by the agent.
            name (str): The name of the agent.
            description (str): A description of the agent's capabilities.
        """
        self.tools = tools
        self.model = model
        self.name = name
        self.description = description
        self.memory = Memory()

    def run(self, task: str) -> str:
        """
        Run the agent on a given task.

        Args:
            task (str): The task to be performed.

        Returns:
            str: The result of the task.
        """
        result = self.perform_specialized_task(task)
        return result

    def step(self, memory_step: ActionStep) -> Optional[str]:
        """
        Process a single step of the agent's operation.

        Args:
            memory_step (ActionStep): The current step in the agent's memory.

        Returns:
            Optional[str]: The result of the step, if any.
        """
        self.memory.add_step(memory_step)
        return None

    def write_memory_to_messages(self) -> List[Dict[str, str]]:
        """
        Convert the agent's memory into a list of message dictionaries.

        Returns:
            List[Dict[str, str]]: A list of messages representing the agent's memory.
        """
        return self.memory.get_full_steps()

    def perform_specialized_task(self, task: str) -> str:
        """
        Perform a specialized task.

        Args:
            task (str): The specialized task to be performed.

        Returns:
            str: The result of the specialized task.
        """
        raise NotImplementedError("This method should be implemented by subclasses.")
