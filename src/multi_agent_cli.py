#!/usr/bin/env python
"""
Multi-Agent CLI System using SmolaGents

This script creates a command-line interface for interacting with a multi-agent system
consisting of a supervisor agent and multiple specialized agents.
"""

import os
import sys
import argparse
from typing import List, Dict, Any, Optional
import readline  # For better command line editing

try:
    from smolagents import CodeAgent, ToolCallingAgent, LiteLLMModel, tool, DuckDuckGoSearchTool
except ImportError:
    print("Error: smolagents package not found. Please install it with:")
    print("pip install smolagents[litellm]")
    sys.exit(1)

# Configure readline for command history
readline.parse_and_bind("tab: complete")
history_file = os.path.expanduser("~/.multi_agent_history")
try:
    readline.read_history_file(history_file)
except FileNotFoundError:
    pass

# Define specialized tools for each agent

@tool
def calculator(expression: str) -> str:
    """
    Evaluates a mathematical expression.
    
    Args:
        expression: The mathematical expression to evaluate.
    """
    try:
        # Using eval with restricted globals for safety
        # Only allow specific mathematical functions
        allowed_names = {
            "abs": abs, "max": max, "min": min, "pow": pow, 
            "round": round, "sum": sum, "divmod": divmod,
            "float": float, "int": int, "sorted": sorted
        }
        
        # Check for potentially dangerous operations
        if any(op in expression for op in ["__", "import", "eval", "exec", "compile", "open"]):
            return "Error: Potentially unsafe operation detected"
            
        result = eval(expression, {"__builtins__": {}}, allowed_names)
        return f"Result: {result}"
    except Exception as e:
        return f"Error evaluating expression: {str(e)}"

@tool
def file_reader(file_path: str) -> str:
    """
    Reads the content of a file.
    
    Args:
        file_path: Path to the file to read.
    """
    try:
        # Basic path sanitization
        file_path = os.path.normpath(file_path)
        
        # Prevent directory traversal attacks
        if ".." in file_path:
            return "Error: Path cannot contain '..' for security reasons"
            
        with open(file_path, 'r') as file:
            content = file.read()
        return f"File content:\n{content}"
    except Exception as e:
        return f"Error reading file: {str(e)}"

@tool
def file_writer(file_path: str, content: str) -> str:
    """
    Writes content to a file.
    
    Args:
        file_path: Path to the file to write.
        content: Content to write to the file.
    """
    try:
        # Basic path sanitization
        file_path = os.path.normpath(file_path)
        
        # Prevent directory traversal attacks
        if ".." in file_path:
            return "Error: Path cannot contain '..' for security reasons"
            
        with open(file_path, 'w') as file:
            file.write(content)
        return f"Successfully wrote to {file_path}"
    except Exception as e:
        return f"Error writing to file: {str(e)}"

@tool
def system_info() -> str:
    """
    Returns basic system information.
    """
    import platform
    return f"""
    System: {platform.system()}
    Node: {platform.node()}
    Release: {platform.release()}
    Version: {platform.version()}
    Machine: {platform.machine()}
    Processor: {platform.processor()}
    Python version: {platform.python_version()}
    """

@tool
def current_time() -> str:
    """
    Returns the current date and time.
    """
    from datetime import datetime
    return f"Current time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

@tool
def get_user_input(prompt: str = None, task: str = None, agent: str = None) -> str:
    """
    Gets input from the user with the given prompt.
    
    Args:
        prompt: The prompt to display to the user.
        task: Alternative way to specify the prompt/task.
        agent: Optional name of the agent requesting input.
    """
    # This will be replaced with the actual implementation in MultiAgentSystem
    return "This is a placeholder. The actual implementation will get user input."

@tool
def list_directory(path: str = ".") -> str:
    """
    Lists files and directories at the specified path.
    
    Args:
        path: The directory path to list (defaults to current directory)
    """
    try:
        # Basic path sanitization
        path = os.path.normpath(path)
        
        # Prevent directory traversal attacks
        if ".." in path:
            return "Error: Path cannot contain '..' for security reasons"
            
        files = os.listdir(path)
        return f"Files in {path}:\n" + "\n".join(files)
    except Exception as e:
        return f"Error listing directory: {str(e)}"

# Create a proper summarize_text tool
class SummarizeTextTool:
    """Tool for summarizing text using an LLM."""
    
    def __init__(self, model=None):
        self.model = model
        
    def __call__(self, text: str, max_length: int = 200) -> str:
        """
        Summarizes text using an LLM.
        
        Args:
            text: The text to summarize.
            max_length: Maximum length of the summary in words.
        """
        if not self.model:
            return "Error: No model available for summarization"
            
        try:
            prompt = [
                {"role": "system", "content": f"You are a text summarization assistant. Summarize the following text in a concise way, using no more than {max_length} words. Maintain the key points and main ideas."},
                {"role": "user", "content": text}
            ]
            
            summary = self.model(prompt)
            return f"Summary:\n{summary}"
        except Exception as e:
            return f"Error summarizing text: {str(e)}"

# We'll create the actual tool instance in the MultiAgentSystem class
# after we have a model instance
@tool
def summarize_text(text: str, max_length: int = 200) -> str:
    """
    Summarizes text using the LLM.
    
    Args:
        text: The text to summarize.
        max_length: Maximum length of the summary in words.
    """
    # This will be replaced with the actual implementation in MultiAgentSystem
    return "This is a placeholder. The actual implementation uses the agent's LLM."

class MultiAgentSystem:
    def __init__(self, model_id: str = None, api_key: str = None, verbose: bool = False):
        """
        Initialize the multi-agent system.
        
        Args:
            model_id: The model ID to use for the agents.
            api_key: API key for the model provider.
            verbose: Whether to enable verbose output.
        """
        self.verbose = verbose
        self.user_input_queue = []
        
        # Set up the model
        model_kwargs = {}
        
        # Handle different provider credentials
        if api_key:
            model_kwargs["api_key"] = api_key
        
        # Check for AWS credentials
        aws_access_key = os.environ.get("AWS_ACCESS_KEY_ID")
        aws_secret_key = os.environ.get("AWS_SECRET_ACCESS_KEY")
        aws_region = os.environ.get("AWS_REGION", "us-east-1")
        
        if aws_access_key and aws_secret_key:
            # Configure for AWS Bedrock
            os.environ["LITELLM_AWS_ACCESS_KEY_ID"] = aws_access_key
            os.environ["LITELLM_AWS_SECRET_ACCESS_KEY"] = aws_secret_key
            os.environ["LITELLM_AWS_REGION_NAME"] = aws_region
            
            # If no model specified, use a Bedrock model
            if not model_id:
                model_id = "anthropic.claude-3-sonnet-20240229-v1:0"
                print(f"Using AWS Bedrock with model: {model_id}")
            
        # Set model ID
        if model_id:
            model_kwargs["model_id"] = model_id
        else:
            # Default to a reasonable model
            model_kwargs["model_id"] = "gpt-3.5-turbo"
            
        # Set temperature for more deterministic responses
        model_kwargs["temperature"] = 0.2
            
        self.model = LiteLLMModel(**model_kwargs)
        
        # Create specialized agents
        self.create_specialized_agents()
        
        # Create supervisor agent
        self.create_supervisor_agent()
        
        print(f"Multi-agent system initialized with model: {model_kwargs.get('model_id')}")
        
    def create_specialized_agents(self):
        """Create the specialized agents with their specific tools."""
        
        # Create the user input tool with our implementation
        def user_input_impl(prompt=None, task=None, agent=None):
            """Implementation of the user input tool."""
            # Use task if prompt is not provided
            display_prompt = prompt if prompt is not None else task
            if display_prompt is None:
                display_prompt = "Please provide input"
                
            # Add agent name if provided
            agent_info = f" [{agent}]" if agent else ""
            
            print(f"\n[Agent{agent_info} is requesting input] {display_prompt}")
            user_response = input("Your response: ")
            return f"User response: {user_response}"
            
        get_user_input.forward = user_input_impl
        
        # Research Agent - handles web searches and information gathering
        self.research_agent = CodeAgent(
            tools=[DuckDuckGoSearchTool(), get_user_input],
            model=self.model,
            name="research_agent",
            description="Performs web searches and gathers information from the internet.",
            verbosity_level=2 if self.verbose else 1,
            max_steps=5,
            additional_authorized_imports=["datetime", "re", "math", "os"]
        )
        
        # Math Agent - handles calculations and mathematical operations
        self.math_agent = CodeAgent(
            tools=[calculator, get_user_input],
            model=self.model,
            name="math_agent",
            description="Performs mathematical calculations and solves math problems.",
            verbosity_level=2 if self.verbose else 1,
            max_steps=3,
            additional_authorized_imports=["math", "statistics"]
        )
        
        # File Agent - handles file operations
        self.file_agent = CodeAgent(
            tools=[file_reader, file_writer, get_user_input, list_directory],
            model=self.model,
            name="file_agent",
            description="Reads from and writes to files on the system and lists directory contents.",
            verbosity_level=2 if self.verbose else 1,
            max_steps=3,
            additional_authorized_imports=["os", "os.path", "re"]
        )
        
        # Utility Agent - handles system information and utilities
        self.utility_agent = CodeAgent(
            tools=[system_info, current_time, get_user_input, list_directory],
            model=self.model,
            name="utility_agent",
            description="Provides system information and utility functions.",
            verbosity_level=2 if self.verbose else 1,
            max_steps=2,
            additional_authorized_imports=["datetime", "os"]
        )
        
        # Create the actual summarize_text tool with our model
        summarize_tool = SummarizeTextTool(self.model)
        summarize_text.forward = summarize_tool.__call__
        
        # Text Processing Agent - handles text summarization and analysis
        self.text_agent = CodeAgent(
            tools=[summarize_text, get_user_input, file_reader],
            model=self.model,
            name="text_agent",
            description="Processes and analyzes text, including summarization.",
            verbosity_level=2 if self.verbose else 1,
            max_steps=3,
            additional_authorized_imports=["re", "os"]
        )
        
        self.specialized_agents = [
            self.research_agent,
            self.math_agent,
            self.file_agent,
            self.utility_agent,
            self.text_agent
        ]
    
    def create_supervisor_agent(self):
        """Create the supervisor agent that manages the specialized agents."""
        self.supervisor = CodeAgent(
            tools=[get_user_input, list_directory],
            model=self.model,
            managed_agents=self.specialized_agents,
            name="supervisor",
            description="Coordinates multiple specialized agents to solve complex tasks.",
            verbosity_level=2 if self.verbose else 1,
            max_steps=10,
            additional_authorized_imports=["datetime", "re", "math", "os", "os.path"]
        )
    
    def process_query(self, query: str) -> str:
        """
        Process a user query through the supervisor agent.
        
        Args:
            query: The user's query or task.
            
        Returns:
            The response from the supervisor agent.
        """
        print(f"\nProcessing query: {query}")
        print("Working...\n")
        
        try:
            result = self.supervisor.run(query)
            return result
        except Exception as e:
            return f"Error processing query: {str(e)}"

def main():
    """Main function to run the multi-agent CLI."""
    parser = argparse.ArgumentParser(description="Multi-Agent CLI System")
    parser.add_argument("--model", type=str, help="Model ID to use (e.g., gpt-4, claude-3-opus-20240229, anthropic.claude-3-sonnet-20240229-v1:0)")
    parser.add_argument("--api-key", type=str, help="API key for the model provider")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
    args = parser.parse_args()
    
    # Check for API key in environment if not provided
    api_key = args.api_key or os.environ.get("OPENAI_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")
    
    # Check for AWS credentials
    aws_creds = os.environ.get("AWS_ACCESS_KEY_ID") and os.environ.get("AWS_SECRET_ACCESS_KEY")
    
    if not api_key and not aws_creds:
        print("Warning: No API key or AWS credentials provided.")
        print("Please set one of the following:")
        print("- OPENAI_API_KEY environment variable")
        print("- ANTHROPIC_API_KEY environment variable")
        print("- AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY for AWS Bedrock")
        print("- Or use --api-key option")
    
    print("Initializing Multi-Agent System...")
    system = MultiAgentSystem(model_id=args.model, api_key=api_key, verbose=args.verbose)
    
    print("\nWelcome to the Multi-Agent CLI!")
    print("Type 'exit', 'quit', or Ctrl+D to exit.")
    print("Type 'help' for assistance.")
    print("Enter your query below:\n")
    
    try:
        while True:
            try:
                query = input("> ")
                
                if query.lower() in ("exit", "quit"):
                    break
                    
                if query.lower() == "help":
                    print("\nAvailable specialized agents:")
                    for agent in system.specialized_agents:
                        print(f"- {agent.name}: {agent.description}")
                    print("\nJust type your query, and the supervisor will delegate to the appropriate agent(s).")
                    continue
                    
                if not query.strip():
                    continue
                    
                response = system.process_query(query)
                print(f"\nResponse:\n{response}\n")
                
            except KeyboardInterrupt:
                print("\nOperation cancelled.")
                continue
                
    except EOFError:
        pass
        
    finally:
        print("\nThank you for using the Multi-Agent CLI!")
        # Save command history
        readline.write_history_file(history_file)

if __name__ == "__main__":
    main()
