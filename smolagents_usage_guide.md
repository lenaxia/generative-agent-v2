# SmolaGents: Comprehensive Usage Guide

## Table of Contents
1. [Introduction](#introduction)
2. [Installation](#installation)
3. [Core Concepts](#core-concepts)
4. [Agent Types](#agent-types)
5. [Models](#models)
6. [Tools](#tools)
7. [Multi-Agent Systems](#multi-agent-systems)
8. [Memory Management](#memory-management)
9. [Debugging and Inspection](#debugging-and-inspection)
10. [Advanced Features](#advanced-features)
11. [Examples](#examples)

## Introduction

SmolaGents is a minimalist yet powerful framework for building AI agents. It offers:

- **Simplicity**: Core logic in ~1000 lines of code with minimal abstractions
- **Model Flexibility**: Support for any LLM (Hugging Face, OpenAI, Anthropic, etc.)
- **Code-First Agents**: First-class support for agents that write actions in code
- **Hub Integration**: Share and load tools to/from Hugging Face Hub

## Installation

```bash
# Basic installation
pip install smolagents

# With optional dependencies
pip install smolagents[transformers]  # For local transformers models
pip install smolagents[litellm]       # For OpenAI/Anthropic APIs
pip install smolagents[e2b]           # For secure remote code execution
pip install smolagents[mlx-lm]        # For MLX models
pip install smolagents[gradio]        # For Gradio UI
```

## Core Concepts

### Agent Architecture

SmolaGents implements the ReAct framework (Reason + Act) where agents solve tasks through multiple steps:

1. **Reasoning**: The agent analyzes the current state and decides what to do
2. **Action**: The agent executes a tool call based on its reasoning
3. **Observation**: The agent observes the result of its action
4. **Repeat**: The cycle continues until the task is complete

```
Initialization: system_prompt + user_task
While loop (ReAct):
  1. Convert memory to messages for LLM
  2. Get LLM completion (action)
  3. Execute action and log results
  4. Run callbacks
  5. (Optional) Revise planning
```

### Basic Agent Usage

```python
from smolagents import CodeAgent, HfApiModel

# Initialize model and agent
model = HfApiModel(model_id="meta-llama/Llama-3.3-70B-Instruct")
agent = CodeAgent(tools=[], model=model, add_base_tools=True)

# Run the agent on a task
result = agent.run("Calculate the 20th Fibonacci number")
```

## Agent Types

### CodeAgent

The preferred agent type that generates tool calls as Python code snippets.

```python
from smolagents import CodeAgent, HfApiModel, DuckDuckGoSearchTool

model = HfApiModel()
agent = CodeAgent(
    tools=[DuckDuckGoSearchTool()],
    model=model,
    additional_authorized_imports=["requests", "bs4"],
    max_steps=5,
    verbosity_level=2
)

result = agent.run("What's the current weather in Paris?")
```

**Parameters**:
- `tools`: List of Tool objects the agent can use
- `model`: Model object for generating responses
- `managed_agents`: List of agents this agent can delegate to
- `additional_authorized_imports`: Python modules the agent can import
- `max_steps`: Maximum number of steps before terminating
- `verbosity_level`: Level of logging (0-2)
- `add_base_tools`: Whether to add default tools
- `system_prompt`: Custom system prompt
- `step_callbacks`: Functions to call after each step
- `planning_interval`: How often to update planning
- `use_e2b_executor`: Whether to use E2B for secure code execution

### ToolCallingAgent

Generates tool calls as JSON objects rather than code.

```python
from smolagents import ToolCallingAgent, HfApiModel, DuckDuckGoSearchTool

model = HfApiModel()
agent = ToolCallingAgent(
    tools=[DuckDuckGoSearchTool()],
    model=model,
    max_steps=5
)

result = agent.run("What's the current weather in Paris?")
```

**Parameters**: Same as CodeAgent except no `additional_authorized_imports` or `use_e2b_executor`

## Models

SmolaGents supports various model backends:

### HfApiModel

Uses Hugging Face's Inference API:

```python
from smolagents import HfApiModel

model = HfApiModel(
    model_id="meta-llama/Llama-3.3-70B-Instruct",
    token="YOUR_HF_TOKEN",  # Optional
    provider="together"     # Optional, specific provider
)
```

### TransformersModel

Runs models locally using transformers:

```python
from smolagents import TransformersModel

model = TransformersModel(
    model_id="meta-llama/Llama-3.2-3B-Instruct",
    device_map="auto"
)
```

### LiteLLMModel

Connects to 100+ LLMs via LiteLLM:

```python
from smolagents import LiteLLMModel

model = LiteLLMModel(
    model_id="anthropic/claude-3-5-sonnet-latest",
    api_key="YOUR_API_KEY",
    temperature=0.2
)
```

### AzureOpenAIServerModel

Connects to Azure OpenAI deployments:

```python
from smolagents import AzureOpenAIServerModel

model = AzureOpenAIServerModel(
    model_id="gpt-4o-mini",
    azure_endpoint="https://example-endpoint.openai.azure.com",
    api_key="YOUR_API_KEY",
    api_version="2024-10-01-preview"
)
```

### MLXModel

Runs models locally using MLX:

```python
from smolagents import MLXModel

model = MLXModel("mlx-community/Qwen2.5-Coder-32B-Instruct-4bit")
```

### Custom Model

Create your own model wrapper:

```python
def custom_model(messages, stop_sequences=None, grammar=None):
    # Your custom implementation
    response = your_llm_client.generate(messages, stop=stop_sequences)
    return response

agent = CodeAgent(tools=[], model=custom_model)
```

## Tools

Tools are functions that agents can call to interact with the world.

### Default Tools

Available when `add_base_tools=True`:

- `DuckDuckGoSearchTool`: Web search via DuckDuckGo
- `PythonInterpreterTool`: Runs Python code (only for ToolCallingAgent)
- `FinalAnswerTool`: Returns the final answer
- `UserInputTool`: Gets input from the user
- `VisitWebpageTool`: Visits a webpage and returns content
- `SpeechToTextTool`: Transcribes audio to text

### Creating Tools

#### Method 1: Using the @tool decorator

```python
from smolagents import tool

@tool
def model_download_tool(task: str) -> str:
    """
    Returns the most downloaded model for a task on Hugging Face Hub.
    
    Args:
        task: The task category to search for.
    """
    from huggingface_hub import list_models
    
    most_downloaded_model = next(iter(list_models(filter=task, sort="downloads", direction=-1)))
    return most_downloaded_model.id
```

#### Method 2: Subclassing Tool

```python
from smolagents import Tool

class ModelDownloadTool(Tool):
    name = "model_download_tool"
    description = "Returns the most downloaded model for a task on Hugging Face Hub."
    inputs = {"task": {"type": "string", "description": "The task category to search for."}}
    output_type = "string"

    def forward(self, task: str) -> str:
        from huggingface_hub import list_models
        
        most_downloaded_model = next(iter(list_models(filter=task, sort="downloads", direction=-1)))
        return most_downloaded_model.id
```

### Sharing and Loading Tools

```python
# Share a tool to Hub
tool.push_to_hub("username/tool-name")

# Load a tool from Hub
from smolagents import load_tool
tool = load_tool("username/tool-name", trust_remote_code=True)

# Import a Space as a tool
from smolagents import Tool
image_tool = Tool.from_space(
    "black-forest-labs/FLUX.1-schnell",
    name="image_generator",
    description="Generate an image from a prompt"
)

# Use LangChain tools
from langchain.agents import load_tools
search_tool = Tool.from_langchain(load_tools(["serpapi"])[0])
```

### Tool Collections

```python
from smolagents import ToolCollection

# From Hub
collection = ToolCollection.from_hub(
    collection_slug="huggingface-tools/diffusion-tools-6630bb19a942c2306a2cdb6f"
)

# From MCP server
from mcp import StdioServerParameters
server_params = StdioServerParameters(command="uv", args=["--quiet", "pubmedmcp@0.1.3"])
with ToolCollection.from_mcp(server_params) as collection:
    agent = CodeAgent(tools=[*collection.tools])
```

## Multi-Agent Systems

Create hierarchical multi-agent systems:

```python
from smolagents import CodeAgent, HfApiModel, DuckDuckGoSearchTool

model = HfApiModel()

# Create specialized agent
web_agent = CodeAgent(
    tools=[DuckDuckGoSearchTool()],
    model=model,
    name="web_search",  # Required for managed agents
    description="Runs web searches for you. Give it your query as an argument."
)

# Create manager agent
manager_agent = CodeAgent(
    tools=[],
    model=model,
    managed_agents=[web_agent]
)

# Run the manager agent
result = manager_agent.run("Who is the CEO of Hugging Face?")
```

## Memory Management

### Accessing Memory

```python
# Access system prompt
system_prompt_step = agent.memory.system_prompt
print(system_prompt_step.system_prompt)

# Access task
task_step = agent.memory.steps[0]
print(task_step.task)

# Access action steps
for step in agent.memory.steps:
    if isinstance(step, ActionStep):
        print(f"Step {step.step_number}: {step.observations}")

# Get full steps as dictionaries
steps_dict = agent.memory.get_full_steps()
```

### Step Callbacks

```python
def update_screenshot(memory_step: ActionStep, agent: CodeAgent) -> None:
    # Do something with the memory step
    memory_step.observations_images = [take_screenshot()]

agent = CodeAgent(
    tools=[],
    model=model,
    step_callbacks=[update_screenshot]
)
```

### Running Step by Step

```python
from smolagents import ActionStep, TaskStep

agent = CodeAgent(tools=[], model=HfApiModel())

# Start a task
task = "Calculate the 20th Fibonacci number"
agent.memory.steps.append(TaskStep(task=task, task_images=[]))

# Run steps manually
final_answer = None
step_number = 1
while final_answer is None and step_number <= 10:
    memory_step = ActionStep(step_number=step_number, observations_images=[])
    final_answer = agent.step(memory_step)
    agent.memory.steps.append(memory_step)
    step_number += 1
    
    # Modify memory if needed
    # agent.memory.steps[-1].observations = "Modified observation"
```

## Debugging and Inspection

### Verbosity Levels

```python
agent = CodeAgent(
    tools=[],
    model=model,
    verbosity_level=2  # 0=quiet, 1=normal, 2=verbose
)
```

### Replaying Runs

```python
# After a run
agent.replay()
```

### OpenTelemetry Instrumentation

```python
# Install: pip install arize-phoenix opentelemetry-sdk opentelemetry-exporter-otlp openinference-instrumentation-smolagents

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from openinference.instrumentation.smolagents import SmolagentsInstrumentor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

# Setup tracer
endpoint = "http://0.0.0.0:6006/v1/traces"  # Phoenix endpoint
trace_provider = TracerProvider()
trace_provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint)))

# Instrument smolagents
SmolagentsInstrumentor().instrument(tracer_provider=trace_provider)

# Run your agents as normal
agent.run("Your task here")
```

### Gradio UI

```python
from smolagents import CodeAgent, HfApiModel, GradioUI

agent = CodeAgent(tools=[], model=HfApiModel())
GradioUI(agent).launch()
```

## Advanced Features

### Secure Code Execution with E2B

```python
# Install: pip install smolagents[e2b]
# Set E2B_API_KEY environment variable

agent = CodeAgent(
    tools=[],
    model=model,
    additional_authorized_imports=["requests", "markdownify"],
    use_e2b_executor=True
)
```

### Planning

```python
agent = CodeAgent(
    tools=[],
    model=model,
    planning_interval=3  # Update plan every 3 steps
)
```

### Custom System Prompts

```python
from smolagents.prompts import CODE_SYSTEM_PROMPT

custom_prompt = CODE_SYSTEM_PROMPT + "\nAdditional instructions here."

agent = CodeAgent(
    tools=[],
    model=model,
    system_prompt=custom_prompt
)
```

### Continuing Conversations

```python
# First interaction
agent.run("Tell me about Paris")

# Continue conversation without resetting memory
agent.run("What about its history?", reset=False)
```

### Sharing Agents to Hub

```python
agent.push_to_hub("username/my-agent")

# Load an agent
from smolagents import CodeAgent
agent = CodeAgent.from_hub("username/my-agent", trust_remote_code=True)
```

## Examples

### Text-to-SQL Agent

```python
from smolagents import tool, CodeAgent, HfApiModel
from sqlalchemy import create_engine, text

engine = create_engine("sqlite:///:memory:")
# ... create tables and insert data ...

@tool
def sql_engine(query: str) -> str:
    """
    Performs SQL queries on the database.
    
    Args:
        query: The SQL query to execute.
    """
    with engine.connect() as con:
        rows = con.execute(text(query))
        return "\n".join(str(row) for row in rows)

agent = CodeAgent(
    tools=[sql_engine],
    model=HfApiModel("meta-llama/Llama-3.1-8B-Instruct")
)

result = agent.run("Who is our highest-paying customer?")
```

### Agentic RAG

```python
from smolagents import Tool, CodeAgent, HfApiModel
from langchain_community.retrievers import BM25Retriever

class RetrieverTool(Tool):
    name = "retriever"
    description = "Retrieves relevant documents from a knowledge base."
    inputs = {"query": {"type": "string", "description": "The search query."}}
    output_type = "string"

    def __init__(self, docs, **kwargs):
        super().__init__(**kwargs)
        self.retriever = BM25Retriever.from_documents(docs, k=5)

    def forward(self, query: str) -> str:
        docs = self.retriever.invoke(query)
        return "\n\n".join([f"Document {i}: {doc.page_content}" for i, doc in enumerate(docs)])

# Initialize with documents
retriever_tool = RetrieverTool(documents)
agent = CodeAgent(tools=[retriever_tool], model=HfApiModel())
result = agent.run("What does the documentation say about model training?")
```

### Web Browser Agent

```python
from smolagents import CodeAgent, tool, HfApiModel
import helium
from selenium import webdriver

@tool
def search_item_ctrl_f(text: str, nth_result: int = 1) -> str:
    """
    Searches for text on the current page.
    
    Args:
        text: The text to search for
        nth_result: Which occurrence to jump to
    """
    # Implementation...

@tool
def go_back() -> None:
    """Goes back to previous page."""
    driver.back()

# Initialize browser
driver = helium.start_chrome(headless=False)

# Create agent
agent = CodeAgent(
    tools=[search_item_ctrl_f, go_back],
    model=HfApiModel(),
    additional_authorized_imports=["helium"],
    step_callbacks=[save_screenshot]  # Function to take screenshots
)

# Import helium for the agent
agent.python_executor("from helium import *", agent.state)

# Run the agent
result = agent.run("Navigate to Wikipedia and find information about AI")
```

### Agent Types and Interfaces

```python
# Base interfaces (for reference)
class BaseAgent(ABC):
    @abstractmethod
    def __init__(self, tools: List['Tool'], model: 'Model', name: str, description: str): pass
    
    @abstractmethod
    def run(self, task: str) -> str: pass
    
    @abstractmethod
    def step(self, memory_step: 'ActionStep') -> Optional[str]: pass
    
    @abstractmethod
    def write_memory_to_messages(self) -> List[Dict[str, str]]: pass

class SupervisorAgent(BaseAgent):
    @abstractmethod
    def __init__(self, tools: List['Tool'], model: 'Model', managed_agents: List[BaseAgent]): pass
    
    @abstractmethod
    def delegate_task(self, task: str) -> str: pass
    
    @abstractmethod
    def coordinate_agents(self) -> None: pass

class SpecializedAgent(BaseAgent):
    @abstractmethod
    def perform_specialized_task(self, task: str) -> str: pass

class Tool(ABC):
    name: str
    
    @abstractmethod
    def forward(self, **kwargs) -> Any: pass
    
    @classmethod
    @abstractmethod
    def from_function(cls, func: Callable) -> 'Tool': pass
    
    @abstractmethod
    def push_to_hub(self, repo_id: str, **kwargs) -> None: pass
    
    @classmethod
    @abstractmethod
    def from_hub(cls, repo_id: str, **kwargs) -> 'Tool': pass

class Model(ABC):
    @abstractmethod
    def __call__(self, messages: List[Dict[str, str]], stop_sequences: List[str] = None) -> str: pass
```

This guide covers the core functionality of SmolaGents. For more detailed information, refer to the official documentation or source code.
