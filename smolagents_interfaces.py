from typing import List, Dict, Union, Any, Callable, Optional, TYPE_CHECKING
from abc import ABC, abstractmethod

if TYPE_CHECKING:
    from .memory import ActionStep, SystemPromptStep, TaskStep, PlanningStep

class BaseAgent(ABC):
    @abstractmethod
    def __init__(self, tools: List['Tool'], model: 'Model', name: str, description: str):
        pass

    @abstractmethod
    def run(self, task: str) -> str:
        pass

    @abstractmethod
    def step(self, memory_step: 'ActionStep') -> Optional[str]:
        pass

    @abstractmethod
    def write_memory_to_messages(self) -> List[Dict[str, str]]:
        pass

class SupervisorAgent(BaseAgent):
    @abstractmethod
    def __init__(self, tools: List['Tool'], model: 'Model', managed_agents: List[BaseAgent]):
        pass

    @abstractmethod
    def delegate_task(self, task: str) -> str:
        pass

    @abstractmethod
    def coordinate_agents(self) -> None:
        pass

class SpecializedAgent(BaseAgent):
    @abstractmethod
    def perform_specialized_task(self, task: str) -> str:
        pass

class Tool(ABC):
    name: str
    description: str
    inputs: Dict[str, Dict[str, str]]
    output_type: str

    @abstractmethod
    def forward(self, **kwargs) -> Any:
        pass

    @classmethod
    @abstractmethod
    def from_function(cls, func: Callable) -> 'Tool':
        pass

    @abstractmethod
    def push_to_hub(self, repo_id: str, **kwargs) -> None:
        pass

    @classmethod
    @abstractmethod
    def from_hub(cls, repo_id: str, **kwargs) -> 'Tool':
        pass

class Model(ABC):
    @abstractmethod
    def __call__(self, messages: List[Dict[str, str]], stop_sequences: List[str] = None) -> str:
        pass

class Memory:
    def __init__(self):
        self.system_prompt: 'SystemPromptStep' = None
        self.steps: List[Union['TaskStep', 'ActionStep', 'PlanningStep']] = []

    @abstractmethod
    def add_step(self, step: Union['TaskStep', 'ActionStep', 'PlanningStep']) -> None:
        pass

    @abstractmethod
    def get_full_steps(self) -> List[Dict]:
        pass

class Planner(ABC):
    @abstractmethod
    def __init__(self, model: Model):
        pass

    @abstractmethod
    def create_plan(self, task: str, current_state: Dict) -> str:
        pass

    @abstractmethod
    def update_plan(self, current_plan: str, new_information: str) -> str:
        pass

class ErrorHandler(ABC):
    @abstractmethod
    def handle_error(self, error: Exception, agent: BaseAgent) -> None:
        pass

    @abstractmethod
    def retry_action(self, action: Callable, max_retries: int = 3) -> Any:
        pass

class ToolCollection:
    @abstractmethod
    def __init__(self, tools: List[Tool]):
        pass

    @classmethod
    @abstractmethod
    def from_hub(cls, collection_slug: str, **kwargs) -> 'ToolCollection':
        pass

    @classmethod
    @abstractmethod
    def from_mcp(cls, server_parameters: Any) -> 'ToolCollection':
        pass

class Deployment:
    @staticmethod
    @abstractmethod
    def push_to_hub(agent: BaseAgent, repo_id: str, **kwargs) -> None:
        pass

    @staticmethod
    @abstractmethod
    def from_hub(repo_id: str, **kwargs) -> BaseAgent:
        pass
