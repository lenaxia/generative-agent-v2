# Comprehensive Usage Guide for smolagents

## Table of Contents
1. Introduction
2. Installation
3. Basic Concepts
   - Agents
   - Tools
   - Models
4. Setting Up Your First Agent
5. Working with Different Models
6. Creating and Using Custom Tools
7. Multi-Agent Systems
8. Memory Management
9. Secure Code Execution
10. Debugging and Inspecting Agent Runs
11. Advanced Features
    - Planning
    - Tool Collections
12. Deployment and Sharing
13. Best Practices
14. Troubleshooting

## 1. Introduction

smolagents is a powerful library for building AI agents that can perform complex tasks using language models and a variety of tools. It supports multi-step reasoning, code execution, and multi-agent collaboration.

## 2. Installation

To install smolagents, use pip:

```bash
pip install smolagents
```

For additional features, you can install optional dependencies:

```bash
pip install "smolagents[transformers]"  # For local Transformers models
pip install "smolagents[litellm]"       # For LiteLLM support
pip install "smolagents[mlx-lm]"        # For MLX support
pip install "smolagents[gradio]"        # For Gradio UI
pip install "smolagents[e2b]"           # For E2B code execution
```

## 3. Basic Concepts

### Agents

Agents are the core components in smolagents. They use language models to make decisions and perform actions using tools. The main types of agents are:

- `CodeAgent`: Writes and executes Python code snippets.
- `ToolCallingAgent`: Uses JSON-like blobs to call tools.

### Tools

Tools are functions that agents can use to interact with the environment or perform specific tasks. They have a name, description, input types, and output type.

### Models

Models are the language models that power the agents. smolagents supports various model types, including:

- `HfApiModel`: Uses Hugging Face's Inference API
- `TransformersModel`: Uses local Transformers models
- `LiteLLMModel`: Supports various providers through LiteLLM
- `AzureOpenAIServerModel`: For Azure OpenAI deployments
- `MLXModel`: Uses MLX for local inference

## 4. Setting Up Your First Agent

Here's how to create a basic agent:

```python
from smolagents import CodeAgent, HfApiModel

model = HfApiModel(model_id="meta-llama/Llama-3.3-70B-Instruct")
agent = CodeAgent(tools=[], model=model, add_base_tools=True)

result = agent.run("What is the 20th Fibonacci number?")
print(result)
```

## 5. Working with Different Models

smolagents supports various model types. Here are examples for different model configurations:

### HfApiModel (Hugging Face Inference API)

```python
from smolagents import HfApiModel

model = HfApiModel(model_id="meta-llama/Llama-3.3-70B-Instruct", token="YOUR_HF_TOKEN")
```

### TransformersModel (Local Transformers)

```python
from smolagents import TransformersModel

model = TransformersModel(model_id="meta-llama/Llama-3.2-3B-Instruct")
```

### LiteLLMModel (OpenAI, Anthropic, etc.)

```python
from smolagents import LiteLLMModel

model = LiteLLMModel(model_id="anthropic/claude-3-5-sonnet-latest", api_key="YOUR_API_KEY")
```

### AzureOpenAIServerModel

```python
from smolagents import AzureOpenAIServerModel

model = AzureOpenAIServerModel(model_id="gpt-4o-mini")
```

### MLXModel

```python
from smolagents import MLXModel

model = MLXModel("mlx-community/Qwen2.5-Coder-32B-Instruct-4bit")
```

## 6. Creating and Using Custom Tools

You can create custom tools using the `@tool` decorator or by subclassing `Tool`:

```python
from smolagents import tool

@tool
def custom_tool(arg1: str, arg2: int) -> str:
    """
    Description of what the tool does.

    Args:
        arg1: Description of arg1
        arg2: Description of arg2
    """
    # Tool logic here
    return result

# Using the custom tool
agent = CodeAgent(tools=[custom_tool], model=model)
```

## 7. Multi-Agent Systems

To create a multi-agent system:

```python
web_agent = CodeAgent(
    tools=[DuckDuckGoSearchTool()],
    model=model,
    name="web_search",
    description="Runs web searches for you. Give it your query as an argument."
)

manager_agent = CodeAgent(
    tools=[], model=model, managed_agents=[web_agent]
)

result = manager_agent.run("Who is the CEO of Hugging Face?")
```

## 8. Memory Management

Agents maintain memory of their actions. You can access and modify this memory:

```python
# Access memory
print(agent.memory.steps)

# Modify memory
agent.memory.steps.append(new_step)

# Run agent with persistent memory
agent.run("New task", reset=False)
```

## 9. Secure Code Execution

By default, `CodeAgent` uses a secure local Python interpreter. For maximum security, you can use E2B:

```python
agent = CodeAgent(
    tools=[your_tools],
    model=model,
    additional_authorized_imports=["requests", "bs4"],
    use_e2b_executor=True
)
```

## 10. Debugging and Inspecting Agent Runs

To debug and inspect agent runs:

```python
# Replay the last run
agent.replay()

# Access logs
print(agent.logs)

# Get memory as messages
messages = agent.write_memory_to_messages()
```

## 11. Advanced Features

### Planning

Enable periodic planning:

```python
agent = CodeAgent(
    tools=[your_tools],
    model=model,
    planning_interval=3
)
```

### Tool Collections

Use tool collections from the Hub or MCP servers:

```python
from smolagents import ToolCollection

tool_collection = ToolCollection.from_hub("collection_slug")
agent = CodeAgent(tools=[*tool_collection.tools], model=model)
```

## 12. Deployment and Sharing

Share your agent to the Hugging Face Hub:

```python
agent.push_to_hub("your-username/your-agent")
```

Load an agent from the Hub:

```python
from smolagents import CodeAgent

agent = CodeAgent.from_hub("username/agent-name", trust_remote_code=True)
```

## 13. Best Practices

- Keep your agent's task clear and specific.
- Use the simplest workflow possible for your use case.
- Provide detailed descriptions for custom tools.
- Use a stronger LLM if you encounter reasoning errors.
- Leverage the planning feature for complex tasks.
- Use multi-agent systems for tasks requiring different specializations.

## 14. Troubleshooting

- If the agent is not performing as expected, try using a more powerful LLM.
- Check the agent's logs and memory to understand its reasoning process.
- Ensure that all necessary tools are provided and properly described.
- For code execution issues, verify that all required imports are authorized.
- If using E2B for code execution, ensure your API key is set correctly.

This guide covers the main aspects of using smolagents. For more detailed information on specific features, refer to the library's documentation and example scripts.
