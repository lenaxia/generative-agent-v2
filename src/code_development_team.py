#!/usr/bin/env python
"""
Code Development Team using SmolaGents

This script creates a team of specialized agents for collaborative code development:
- Product Manager: Defines requirements and coordinates the team
- Architect: Designs the overall structure and approach
- Designer: Creates detailed design documents and interface specifications
- Coder: Implements the actual code
- Test Writer: Creates tests for the code
- Reviewer: Reviews the code for quality and issues
- Approver: Makes final approval decisions

The agents work together in an iterative process to develop code based on user requirements.
"""

import os
import sys
import argparse
from typing import List, Dict, Any, Optional
import readline  # For better command line editing
import json
import tempfile
import logging
import uuid
import datetime
import difflib
import re

try:
    from smolagents import CodeAgent, LiteLLMModel, tool
except ImportError:
    print("Error: smolagents package not found. Please install it with:")
    print("pip install smolagents[litellm]")
    sys.exit(1)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("code_development_team")

# Configure readline for command history
readline.parse_and_bind("tab: complete")
history_file = os.path.expanduser("~/.code_team_history")
try:
    readline.read_history_file(history_file)
except FileNotFoundError:
    pass

# Define specialized tools for the development team

@tool
def save_code(filename: str, code: str) -> str:
    """
    Saves code to a file in the current workspace directory.
    
    Args:
        filename: Name of the file to save
        code: Code content to save
    """
    try:
        # Get the current workspace directory from the tool's state
        workspace_dir = os.environ.get("CURRENT_WORKSPACE_DIR", "workspace/default")
        
        # Create full path with workspace directory
        full_path = os.path.join(workspace_dir, filename)
        
        # Create directories if they don't exist
        directory = os.path.dirname(full_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory)
            
        with open(full_path, 'w') as file:
            file.write(code)
        return f"Successfully saved code to {full_path}"
    except Exception as e:
        return f"Error saving code: {str(e)}"

@tool
def save_code_part(filename: str, code: str, part_number: int, total_parts: int) -> str:
    """
    Saves a part of a larger code file to manage token limits.
    
    Args:
        filename: Name of the file to save
        code: Code content for this part
        part_number: Current part number (1-based)
        total_parts: Total number of parts expected
    """
    try:
        # Get the current workspace directory from the tool's state
        workspace_dir = os.environ.get("CURRENT_WORKSPACE_DIR", "workspace/default")
        
        # Create full path with workspace directory
        full_path = os.path.join(workspace_dir, filename)
        
        # Create directories if they don't exist
        directory = os.path.dirname(full_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory)
        
        # Create temp file for parts if this is the first part
        temp_parts_dir = os.path.join(workspace_dir, ".temp_parts")
        if not os.path.exists(temp_parts_dir):
            os.makedirs(temp_parts_dir)
            
        # Save this part to a temporary file
        part_filename = os.path.join(temp_parts_dir, f"{os.path.basename(filename)}.part{part_number}")
        with open(part_filename, 'w') as file:
            file.write(code)
            
        # Check if we have all parts
        expected_parts = [os.path.join(temp_parts_dir, f"{os.path.basename(filename)}.part{i+1}") 
                         for i in range(total_parts)]
        
        all_parts_exist = all(os.path.exists(part) for part in expected_parts)
        
        if all_parts_exist:
            # Combine all parts into the final file
            with open(full_path, 'w') as outfile:
                for part_file in expected_parts:
                    with open(part_file, 'r') as infile:
                        outfile.write(infile.read())
                    # Clean up part file
                    os.remove(part_file)
            return f"Successfully saved complete file to {full_path} (combined {total_parts} parts)"
        else:
            return f"Successfully saved part {part_number} of {total_parts} for {filename}"
    except Exception as e:
        return f"Error saving code part: {str(e)}"

@tool
def patch_file(filename: str, patch_content: str) -> str:
    """
    Applies a patch to an existing file using unified diff format.
    
    Args:
        filename: Name of the file to patch
        patch_content: Patch content in unified diff format
    """
    try:
        # Get the current workspace directory from the tool's state
        workspace_dir = os.environ.get("CURRENT_WORKSPACE_DIR", "workspace/default")
        
        # Create full path with workspace directory
        full_path = os.path.join(workspace_dir, filename)
        
        if not os.path.exists(full_path):
            return f"Error: File {full_path} does not exist"
            
        # Read the original file
        with open(full_path, 'r') as file:
            original_content = file.readlines()
            
        # Apply the patch
        patch_lines = patch_content.splitlines(True)
        patched_content = difflib.unified_diff(original_content, patch_lines)
        
        # Write the patched file
        with open(full_path, 'w') as file:
            file.writelines(patched_content)
            
        return f"Successfully patched file {full_path}"
    except Exception as e:
        return f"Error patching file: {str(e)}"

@tool
def edit_file_section(filename: str, start_marker: str, end_marker: str, new_content: str) -> str:
    """
    Edits a section of a file between two marker strings.
    
    Args:
        filename: Name of the file to edit
        start_marker: String marking the beginning of the section to replace
        end_marker: String marking the end of the section to replace
        new_content: New content to insert between the markers
    """
    try:
        # Get the current workspace directory from the tool's state
        workspace_dir = os.environ.get("CURRENT_WORKSPACE_DIR", "workspace/default")
        
        # Create full path with workspace directory
        full_path = os.path.join(workspace_dir, filename)
        
        if not os.path.exists(full_path):
            return f"Error: File {full_path} does not exist"
            
        # Read the original file
        with open(full_path, 'r') as file:
            content = file.read()
            
        # Find the section to replace
        pattern = re.escape(start_marker) + r'(.*?)' + re.escape(end_marker)
        replacement = start_marker + new_content + end_marker
        
        # Use regex with DOTALL flag to match across multiple lines
        new_content = re.sub(pattern, replacement, content, flags=re.DOTALL)
        
        # Write the modified content back to the file
        with open(full_path, 'w') as file:
            file.write(new_content)
            
        return f"Successfully edited section in {full_path}"
    except Exception as e:
        return f"Error editing file section: {str(e)}"

@tool
def read_code(filename: str) -> str:
    """
    Reads code from a file in the current workspace directory.
    
    Args:
        filename: Name of the file to read
    """
    try:
        # Get the current workspace directory from the tool's state
        workspace_dir = os.environ.get("CURRENT_WORKSPACE_DIR", "workspace/default")
        
        # Create full path with workspace directory
        full_path = os.path.join(workspace_dir, filename)
        
        if not os.path.exists(full_path):
            return f"File {full_path} does not exist"
        with open(full_path, 'r') as file:
            content = file.read()
        return f"Content of {full_path}:\n{content}"
    except Exception as e:
        return f"Error reading file: {str(e)}"

@tool
def read_file_section(filename: str, start_line: int = None, end_line: int = None, max_lines: int = 200) -> str:
    """
    Reads a section of a file by line numbers to manage token usage.
    
    Args:
        filename: Name of the file to read
        start_line: First line to read (1-based, optional)
        end_line: Last line to read (1-based, optional)
        max_lines: Maximum number of lines to read if start/end not specified
    """
    try:
        # Get the current workspace directory from the tool's state
        workspace_dir = os.environ.get("CURRENT_WORKSPACE_DIR", "workspace/default")
        
        # Create full path with workspace directory
        full_path = os.path.join(workspace_dir, filename)
        
        if not os.path.exists(full_path):
            return f"File {full_path} does not exist"
            
        # Read the file content
        with open(full_path, 'r') as file:
            lines = file.readlines()
            
        # Get file stats
        total_lines = len(lines)
        
        # Adjust line numbers (convert to 0-based)
        if start_line is not None:
            start_idx = max(0, start_line - 1)
        else:
            start_idx = 0
            
        if end_line is not None:
            end_idx = min(total_lines, end_line)
        elif start_line is not None:
            end_idx = min(total_lines, start_idx + max_lines)
        else:
            end_idx = min(total_lines, max_lines)
            
        # Extract the requested section
        section = lines[start_idx:end_idx]
        
        return (f"Content of {full_path} (lines {start_idx+1}-{end_idx} of {total_lines}):\n"
                f"{''.join(section)}")
    except Exception as e:
        return f"Error reading file section: {str(e)}"

@tool
def list_files(path: str = ".") -> str:
    """
    Lists files in the specified directory within the workspace.
    
    Args:
        path: Directory path to list files from (relative to workspace)
    """
    try:
        # Get the current workspace directory from the tool's state
        workspace_dir = os.environ.get("CURRENT_WORKSPACE_DIR", "workspace/default")
        
        # Create full path with workspace directory
        full_path = os.path.join(workspace_dir, path)
        
        if not os.path.exists(full_path):
            return f"Directory {full_path} does not exist"
            
        files = os.listdir(full_path)
        return f"Files in {full_path}:\n" + "\n".join(files)
    except Exception as e:
        return f"Error listing files: {str(e)}"

@tool
def run_tests(test_file: str, code_file: str = None) -> str:
    """
    Runs tests on the specified code.
    
    Args:
        test_file: Name of the test file to run
        code_file: Optional name of the code file being tested
    """
    try:
        import unittest
        import importlib.util
        import sys
        
        # Get the current workspace directory from the tool's state
        workspace_dir = os.environ.get("CURRENT_WORKSPACE_DIR", "workspace/default")
        
        # Create full paths with workspace directory
        test_file_path = os.path.join(workspace_dir, test_file)
        code_file_path = os.path.join(workspace_dir, code_file) if code_file else None
        
        # Create a temporary directory for test execution
        with tempfile.TemporaryDirectory() as temp_dir:
            # Copy the test file to the temp directory
            with open(test_file_path, 'r') as src_file:
                test_content = src_file.read()
            
            temp_test_path = os.path.join(temp_dir, os.path.basename(test_file))
            with open(temp_test_path, 'w') as dest_file:
                dest_file.write(test_content)
            
            # If code file is provided, copy it too
            if code_file_path:
                with open(code_file_path, 'r') as src_file:
                    code_content = src_file.read()
                
                temp_code_path = os.path.join(temp_dir, os.path.basename(code_file))
                with open(temp_code_path, 'w') as dest_file:
                    dest_file.write(code_content)
            
            # Add temp directory to path
            sys.path.insert(0, temp_dir)
            
            # Load the test module
            test_module_name = os.path.splitext(os.path.basename(test_file))[0]
            spec = importlib.util.spec_from_file_location(test_module_name, temp_test_path)
            test_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(test_module)
            
            # Run the tests
            loader = unittest.TestLoader()
            suite = loader.loadTestsFromModule(test_module)
            
            # Use a custom test runner to capture output
            class StringTestRunner(unittest.TextTestRunner):
                def __init__(self):
                    self.output = ""
                    super().__init__(stream=None)
                
                def _makeResult(self):
                    return _StringTestResult(self)
            
            class _StringTestResult(unittest.TextTestResult):
                def __init__(self, runner):
                    self._runner = runner
                    super().__init__(stream=None, descriptions=True, verbosity=2)
                
                def addSuccess(self, test):
                    self._runner.output += f"PASS: {test}\n"
                    super().addSuccess(test)
                
                def addError(self, test, err):
                    self._runner.output += f"ERROR: {test}\n{self._exc_info_to_string(err, test)}\n"
                    super().addError(test, err)
                
                def addFailure(self, test, err):
                    self._runner.output += f"FAIL: {test}\n{self._exc_info_to_string(err, test)}\n"
                    super().addFailure(test, err)
            
            runner = StringTestRunner()
            runner.run(suite)
            
            # Remove temp directory from path
            sys.path.pop(0)
            
            return f"Test results for {test_file}:\n{runner.output}"
    except Exception as e:
        return f"Error running tests: {str(e)}"

@tool
def get_user_input(prompt: str) -> str:
    """
    Gets input from the user with the given prompt.
    
    Args:
        prompt: The prompt to display to the user.
    """
    try:
        # Display the prompt with clear formatting
        print(f"\n[User Input Required] {prompt}")
        print("-" * 40)
        
        # Get multiline input if needed
        if "multiple lines" in prompt.lower() or "multiline" in prompt.lower():
            print("Enter your response (type 'END' on a new line when finished):")
            lines = []
            while True:
                line = input()
                if line.strip() == "END":
                    break
                lines.append(line)
            user_response = "\n".join(lines)
        else:
            # Single line input
            user_response = input("Your response: ")
        
        # Log the interaction
        logger.info(f"User input requested: {prompt}")
        logger.info(f"User response received (length: {len(user_response)})")
        
        return f"User response: {user_response}"
    except KeyboardInterrupt:
        return "User input cancelled."
    except Exception as e:
        logger.error(f"Error getting user input: {str(e)}")
        return f"Error getting user input: {str(e)}"

@tool
def execute_code(code_file: str, args: str = "") -> str:
    """
    Executes a Python code file and returns the output.
    
    Args:
        code_file: Name of the file to execute
        args: Optional command-line arguments to pass to the script
    """
    try:
        import subprocess
        
        # Get the current workspace directory from the tool's state
        workspace_dir = os.environ.get("CURRENT_WORKSPACE_DIR", "workspace/default")
        
        # Create full path with workspace directory
        full_path = os.path.join(workspace_dir, code_file)
        
        result = subprocess.run(
            [sys.executable, full_path] + args.split(),
            capture_output=True,
            text=True,
            timeout=30  # Timeout after 30 seconds
        )
        
        output = f"Exit code: {result.returncode}\n"
        if result.stdout:
            output += f"Standard output:\n{result.stdout}\n"
        if result.stderr:
            output += f"Standard error:\n{result.stderr}\n"
        
        return output
    except subprocess.TimeoutExpired:
        return "Error: Code execution timed out after 30 seconds"
    except Exception as e:
        return f"Error executing code: {str(e)}"

@tool
def create_diagram(diagram_name: str, diagram_code: str) -> str:
    """
    Creates a diagram using PlantUML or Mermaid syntax and saves it.
    
    Args:
        diagram_name: Name of the diagram file to save (without extension)
        diagram_code: PlantUML or Mermaid code for the diagram
    """
    try:
        # Get the current workspace directory from the tool's state
        workspace_dir = os.environ.get("CURRENT_WORKSPACE_DIR", "workspace/default")
        
        # Determine if it's PlantUML or Mermaid based on content
        is_plantuml = "@startuml" in diagram_code or "@startmindmap" in diagram_code
        
        # Save the diagram code
        extension = "puml" if is_plantuml else "mmd"
        filename = f"{diagram_name}.{extension}"
        
        # Create full path with workspace directory
        full_path = os.path.join(workspace_dir, filename)
        
        # Create directories if they don't exist
        directory = os.path.dirname(full_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory)
        
        with open(full_path, 'w') as file:
            file.write(diagram_code)
            
        return f"Diagram code saved to {full_path}. You can render this using PlantUML or Mermaid tools."
    except Exception as e:
        return f"Error creating diagram: {str(e)}"

@tool
def request_clarification(question: str, agent_name: str) -> str:
    """
    Requests clarification from the Product Manager about requirements or specifications.
    
    Args:
        question: The question or clarification request
        agent_name: The name of the agent requesting clarification
    """
    try:
        # Format the clarification request
        formatted_question = f"[Clarification Request from {agent_name}] {question}"
        
        # Log the clarification request
        logger.info(formatted_question)
        
        # This will be handled by the CodeDevelopmentTeam class's clarification queue
        # The actual implementation is in the request_clarification_impl function
        # that's assigned to request_clarification.forward in create_team_agents()
        
        # Return a placeholder response that will be replaced by the actual implementation
        return f"Clarification request from {agent_name} received: {question}"
    except Exception as e:
        logger.error(f"Error processing clarification request: {str(e)}")
        return f"Error processing clarification request: {str(e)}"

@tool
def create_component_file(component_name: str, content: str) -> str:
    """
    Creates a component design file in the components directory.
    
    Args:
        component_name: Name of the component
        content: Content of the component design file
    """
    try:
        # Get the current workspace directory from the tool's state
        workspace_dir = os.environ.get("CURRENT_WORKSPACE_DIR", "workspace/default")
        
        # Create components directory if it doesn't exist
        components_dir = os.path.join(workspace_dir, "docs", "components")
        if not os.path.exists(components_dir):
            os.makedirs(components_dir)
            
        # Create the file
        file_name = os.path.join(components_dir, f"{component_name.replace(' ', '_')}.md")
        with open(file_name, 'w') as file:
            file.write(content)
            
        return f"Successfully created component file: {file_name}"
    except Exception as e:
        return f"Error creating component file: {str(e)}"

@tool
def write_design_document(doc_type: str, content: str) -> str:
    """
    Writes a design document to the docs directory.
    
    Args:
        doc_type: Type of design document (e.g., 'low_level_design', 'interface_definitions')
        content: Content of the design document
    """
    try:
        # Get the current workspace directory from the tool's state
        workspace_dir = os.environ.get("CURRENT_WORKSPACE_DIR", "workspace/default")
        
        # Create docs directory if it doesn't exist
        docs_dir = os.path.join(workspace_dir, "docs")
        if not os.path.exists(docs_dir):
            os.makedirs(docs_dir)
            
        # Create the file
        file_name = os.path.join(docs_dir, f"{doc_type}.md")
        with open(file_name, 'w') as file:
            file.write(content)
            
        return f"Successfully wrote design document: {file_name}"
    except Exception as e:
        return f"Error writing design document: {str(e)}"

@tool
def write_design_document_part(doc_type: str, content: str, part_number: int, total_parts: int) -> str:
    """
    Writes a part of a design document to manage token limits.
    
    Args:
        doc_type: Type of design document (e.g., 'low_level_design')
        content: Content for this part of the document
        part_number: Current part number (1-based)
        total_parts: Total number of parts expected
    """
    try:
        # Get the current workspace directory from the tool's state
        workspace_dir = os.environ.get("CURRENT_WORKSPACE_DIR", "workspace/default")
        
        # Create docs directory if it doesn't exist
        docs_dir = os.path.join(workspace_dir, "docs")
        if not os.path.exists(docs_dir):
            os.makedirs(docs_dir)
        
        # Create temp directory for parts if needed
        temp_parts_dir = os.path.join(workspace_dir, ".temp_parts")
        if not os.path.exists(temp_parts_dir):
            os.makedirs(temp_parts_dir)
            
        # Save this part to a temporary file
        part_filename = os.path.join(temp_parts_dir, f"{doc_type}.md.part{part_number}")
        with open(part_filename, 'w') as file:
            file.write(content)
            
        # Check if we have all parts
        expected_parts = [os.path.join(temp_parts_dir, f"{doc_type}.md.part{i+1}") 
                         for i in range(total_parts)]
        
        all_parts_exist = all(os.path.exists(part) for part in expected_parts)
        
        if all_parts_exist:
            # Combine all parts into the final file
            file_name = os.path.join(docs_dir, f"{doc_type}.md")
            with open(file_name, 'w') as outfile:
                for part_file in expected_parts:
                    with open(part_file, 'r') as infile:
                        outfile.write(infile.read())
                    # Clean up part file
                    os.remove(part_file)
            return f"Successfully wrote complete design document: {file_name} (combined {total_parts} parts)"
        else:
            return f"Successfully saved part {part_number} of {total_parts} for {doc_type}.md"
    except Exception as e:
        return f"Error writing design document part: {str(e)}"

@tool
def estimate_token_count(text: str) -> str:
    """
    Estimates the number of tokens in a text string.
    
    Args:
        text: The text to estimate tokens for
    """
    try:
        # Simple estimation: ~4 characters per token for English text
        char_count = len(text)
        estimated_tokens = char_count // 4
        
        return f"Estimated token count: {estimated_tokens} (based on {char_count} characters)"
    except Exception as e:
        return f"Error estimating token count: {str(e)}"

class CodeDevelopmentTeam:
    def __init__(self, model_id: str = None, api_key: str = None, verbose: bool = False):
        """
        Initialize the code development team.
        
        Args:
            model_id: The model ID to use for the agents.
            api_key: API key for the model provider.
            verbose: Whether to enable verbose output.
        """
        self.verbose = verbose
        self.workspace = {}  # Shared workspace for the team
        self.clarification_queue = []  # Queue for clarification requests
        
        # Create workspace directory if it doesn't exist
        self.workspace_root = "workspace"
        if not os.path.exists(self.workspace_root):
            os.makedirs(self.workspace_root)
        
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
                logger.info(f"Using AWS Bedrock with model: {model_id}")
            
        # Set model ID
        if model_id:
            model_kwargs["model_id"] = model_id
        else:
            # Default to a reasonable model
            model_kwargs["model_id"] = "gpt-4"
            
        # Set temperature for more deterministic responses
        model_kwargs["temperature"] = 0.2
            
        self.model = LiteLLMModel(**model_kwargs)
        
        # Create the team agents
        self.create_team_agents()
        
        logger.info(f"Code Development Team initialized with model: {model_kwargs.get('model_id')}")
        
    def create_workspace_directory(self, project_name=None):
        """
        Create a new workspace directory for the current project.
        
        Args:
            project_name: Optional name for the project. If not provided, a timestamp will be used.
            
        Returns:
            The path to the created workspace directory.
        """
        # Generate a unique project ID
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        project_id = str(uuid.uuid4())[:8]
        
        # Create project name
        if project_name:
            # Clean up project name to be filesystem-friendly
            project_name = "".join(c if c.isalnum() or c in ['-', '_'] else '_' for c in project_name)
            project_name = project_name[:50]  # Limit length
            dir_name = f"{timestamp}_{project_name}_{project_id}"
        else:
            dir_name = f"{timestamp}_{project_id}"
        
        # Create the full workspace path
        workspace_dir = os.path.join(self.workspace_root, dir_name)
        
        # Create the directory
        if not os.path.exists(workspace_dir):
            os.makedirs(workspace_dir)
            
        # Create subdirectories
        os.makedirs(os.path.join(workspace_dir, "docs"), exist_ok=True)
        os.makedirs(os.path.join(workspace_dir, "src"), exist_ok=True)
        os.makedirs(os.path.join(workspace_dir, "tests"), exist_ok=True)
        
        # Set the current workspace directory in environment variable
        os.environ["CURRENT_WORKSPACE_DIR"] = workspace_dir
        
        return workspace_dir
        
    def create_team_agents(self):
        """Create the specialized agents for the code development team."""
        
        # Create the user input tool with our implementation
        def user_input_impl(prompt):
            """Implementation of the user input tool."""
            print(f"\n[Agent is requesting input] {prompt}")
            
            # Handle multiline input if needed
            if "multiple lines" in prompt.lower() or "multiline" in prompt.lower():
                print("Enter your response (type 'END' on a new line when finished):")
                lines = []
                while True:
                    line = input()
                    if line.strip() == "END":
                        break
                    lines.append(line)
                user_response = "\n".join(lines)
            else:
                # Single line input
                user_response = input("Your response: ")
                
            return f"User response: {user_response}"
            
        get_user_input.forward = user_input_impl
        
        # Create the clarification request tool with our implementation
        def request_clarification_impl(question, agent_name):
            """Implementation of the clarification request tool."""
            self.clarification_queue.append({
                "question": question,
                "agent_name": agent_name,
                "status": "pending",
                "timestamp": datetime.datetime.now().isoformat()
            })
            print(f"\n[{agent_name} is requesting clarification] {question}")
            return f"Clarification request submitted. The Product Manager will address this soon."
            
        request_clarification.forward = request_clarification_impl
        
        # Common tools for all agents
        common_tools = [
            get_user_input, 
            read_code, 
            read_file_section,
            list_files, 
            request_clarification,
            estimate_token_count
        ]
        
        # Common authorized imports for all agents
        common_imports = ["os", "os.path", "re", "datetime", "json", "math", "sys", 
                          "time", "random", "statistics", "collections", "itertools", 
                          "typing", "inspect", "unicodedata", "queue", "stat"]
        
        # Product Manager - defines requirements and coordinates the team
        self.product_manager = CodeAgent(
            tools=common_tools,
            model=self.model,
            name="product_manager",
            description="Defines product requirements and coordinates the development team.",
            verbosity_level=2 if self.verbose else 1,
            max_steps=5,
            additional_authorized_imports=common_imports
        )
        
        # Architect - designs the overall structure and approach
        self.architect = CodeAgent(
            tools=common_tools + [save_code, save_code_part, create_diagram],
            model=self.model,
            name="architect",
            description="Designs the high-level architecture, system components, and their interactions.",
            verbosity_level=2 if self.verbose else 1,
            max_steps=5,
            additional_authorized_imports=common_imports + ["inspect"]
        )
        
        # Designer - creates detailed design documents
        self.designer = CodeAgent(
            tools=common_tools + [
                save_code, 
                save_code_part, 
                create_diagram, 
                create_component_file, 
                write_design_document,
                write_design_document_part
            ],
            model=self.model,
            name="designer",
            description="Creates detailed design documents, interface specifications, and data structure definitions.",
            verbosity_level=2 if self.verbose else 1,
            max_steps=8,
            additional_authorized_imports=common_imports + ["inspect", "typing"]
        )
        
        # Coder - implements the actual code
        self.coder = CodeAgent(
            tools=common_tools + [
                save_code, 
                save_code_part, 
                patch_file, 
                edit_file_section, 
                execute_code
            ],
            model=self.model,
            name="coder",
            description="Implements the code based on the architect's design and designer's specifications.",
            verbosity_level=2 if self.verbose else 1,
            max_steps=8,
            additional_authorized_imports=common_imports + ["inspect", "typing", "collections", "itertools"]
        )
        
        # Test Writer - creates tests for the code
        self.test_writer = CodeAgent(
            tools=common_tools + [save_code, save_code_part, run_tests],
            model=self.model,
            name="test_writer",
            description="Creates tests for the code to ensure it works correctly.",
            verbosity_level=2 if self.verbose else 1,
            max_steps=5,
            additional_authorized_imports=common_imports + ["unittest", "pytest", "typing"]
        )
        
        # Reviewer - reviews the code for quality and issues
        self.reviewer = CodeAgent(
            tools=common_tools + [run_tests, patch_file, edit_file_section],
            model=self.model,
            name="reviewer",
            description="Reviews the code for quality, bugs, and potential improvements.",
            verbosity_level=2 if self.verbose else 1,
            max_steps=5,
            additional_authorized_imports=common_imports + ["inspect"]
        )
        
        # Approver - makes final approval decisions
        self.approver = CodeAgent(
            tools=common_tools + [run_tests, execute_code],
            model=self.model,
            name="approver",
            description="Makes final approval decisions on the code.",
            verbosity_level=2 if self.verbose else 1,
            max_steps=3,
            additional_authorized_imports=common_imports
        )
        
        # Create the team list
        self.team_agents = [
            self.product_manager,
            self.architect,
            self.designer,
            self.coder,
            self.test_writer,
            self.reviewer,
            self.approver
        ]
    
    def process_clarification_requests(self):
        """Process any pending clarification requests by asking the Product Manager."""
        if not self.clarification_queue:
            return
            
        print("\n--- Processing Clarification Requests ---")
        
        # Process each pending request
        for i, request in enumerate(self.clarification_queue):
            if request["status"] == "pending":
                print(f"\nProcessing clarification request from {request['agent_name']}: {request['question']}")
                
                # Ask the Product Manager to address the clarification
                clarification = self.product_manager.run(
                    f"You are the Product Manager. The {request['agent_name']} has requested clarification:\n\n"
                    f"{request['question']}\n\n"
                    "Please provide a detailed response. If you need more information from the user, "
                    "use the get_user_input tool to ask them directly."
                )
                
                # Update the request status and response
                self.clarification_queue[i]["status"] = "resolved"
                self.clarification_queue[i]["response"] = clarification
                self.clarification_queue[i]["resolved_at"] = datetime.datetime.now().isoformat()
                
                # Add the clarification to the workspace
                if "clarifications" not in self.workspace:
                    self.workspace["clarifications"] = []
                    
                self.workspace["clarifications"].append({
                    "question": request["question"],
                    "agent_name": request["agent_name"],
                    "response": clarification,
                    "timestamp": request["timestamp"],
                    "resolved_at": self.clarification_queue[i]["resolved_at"]
                })
                
                print(f"\nClarification provided: {clarification}\n")
    
    def develop_code(self, requirement: str) -> Dict[str, Any]:
        """
        Run the full code development process with the team.
        
        Args:
            requirement: The initial requirement or task description.
            
        Returns:
            A dictionary containing the development artifacts.
        """
        # Extract a project name from the requirement (first few words)
        words = requirement.split()
        project_name = "_".join(words[:5]) if len(words) > 0 else None
        
        # Create a new workspace directory for this project
        workspace_dir = self.create_workspace_directory(project_name)
        print(f"\nCreated workspace directory: {workspace_dir}")
        print(f"\nStarting code development process for: {requirement}")
        print("Working with the team...\n")
        
        # Initialize the workspace
        self.workspace = {
            "requirement": requirement,
            "workspace_dir": workspace_dir,
            "design_docs": {},
            "code_files": {},
            "test_files": {},
            "review_comments": [],
            "approval_status": "Not Started",
            "clarifications": []
        }
        
        # Reset clarification queue
        self.clarification_queue = []
        
        try:
            # Step 1: Product Manager refines requirements
            print("\n--- Step 1: Product Manager refining requirements ---")
            pm_result = self.product_manager.run(
                f"You are the Product Manager. Analyze and refine these requirements: {requirement}\n"
                "Create a clear, detailed specification that the development team can work from.\n"
                "Ask the user for any clarifications needed using the get_user_input tool.\n\n"
                "You can use the following libraries in your code: os, os.path, re, datetime, json, math, sys, "
                "time, random, statistics, collections, itertools, typing, inspect, unicodedata, queue, stat."
            )
            self.workspace["refined_requirements"] = pm_result
            print(f"\nRefined Requirements:\n{pm_result}\n")
            
            # Save the refined requirements to the workspace
            with open(os.path.join(workspace_dir, "requirements.md"), 'w') as f:
                f.write(pm_result)
            
            # Step 2: Architect creates high-level design
            print("\n--- Step 2: Architect creating high-level design ---")
            arch_result = self.architect.run(
                f"You are the Architect. Based on these requirements:\n\n{self.workspace['refined_requirements']}\n\n"
                "Create a high-level design document that includes:\n"
                "1. Overall system architecture\n"
                "2. Key components and their interactions\n"
                "3. Technology stack recommendations\n"
                "4. System constraints and considerations\n"
                "5. High-level data flow\n\n"
                "Save your design as 'docs/high_level_design.md' using the save_code tool.\n"
                "For longer documents, use save_code_part to split the document into manageable parts.\n\n"
                "Also create an architecture diagram using the create_diagram tool. Use PlantUML or Mermaid syntax.\n\n"
                "If you need any clarification about the requirements, use the request_clarification tool.\n\n"
                "Use the estimate_token_count tool to ensure your documents don't exceed token limits.\n\n"
                "You can use the following libraries in your code: os, os.path, re, datetime, json, math, sys, "
                "time, random, statistics, collections, itertools, typing, inspect, unicodedata, queue, stat."
            )
            
            # Process any clarification requests
            self.process_clarification_requests()
            
            # Update workspace with high-level design
            high_level_design_path = os.path.join(workspace_dir, 'docs/high_level_design.md')
            if os.path.exists(high_level_design_path):
                with open(high_level_design_path, 'r') as f:
                    self.workspace["design_docs"]["high_level_design"] = f.read()
            
            print(f"\nHigh-Level Architecture Design Complete\n")
            
            # Step 3: Designer creates detailed design documents
            print("\n--- Step 3: Designer creating detailed design documents ---")
            designer_result = self.designer.run(
                f"You are the Designer. Based on the requirements and high-level design:\n\n"
                f"Requirements: {self.workspace['refined_requirements']}\n\n"
                f"High-Level Design: {self.workspace['design_docs'].get('high_level_design', 'Not available')}\n\n"
                "Create the following detailed design documents:\n"
                "1. Low-level design document with detailed component specifications\n"
                "2. Interface definitions with clear method signatures and parameters\n"
                "3. Data structure definitions with types and relationships\n"
                "4. Component interaction diagrams using the create_diagram tool\n\n"
                "For each component identified in the high-level design, create a separate component design document.\n\n"
                "For longer documents, use write_design_document_part to split the document into manageable parts.\n"
                "Use the estimate_token_count tool to ensure your documents don't exceed token limits.\n\n"
                "Use the write_design_document tool to save the main design documents with the following doc_types:\n"
                "- 'low_level_design' for the low-level design document\n"
                "- 'interface_definitions' for interface definitions\n"
                "- 'data_structures' for data structure definitions\n\n"
                "Use the create_component_file tool to create individual component design files.\n\n"
                "Make sure all interfaces are explicitly defined with proper typing information.\n\n"
                "If you need any clarification about the requirements or high-level design, use the request_clarification tool.\n\n"
                "You can use the following libraries in your code: os, os.path, re, datetime, json, math, sys, "
                "time, random, statistics, collections, itertools, typing, inspect, unicodedata, queue, stat."
            )
            
            # Process any clarification requests
            self.process_clarification_requests()
            
            # Update workspace with detailed design documents
            design_docs = {}
            docs_dir = os.path.join(workspace_dir, 'docs')
            if os.path.exists(docs_dir):
                for root, dirs, files in os.walk(docs_dir):
                    for file in files:
                        if file.endswith('.md'):
                            file_path = os.path.join(root, file)
                            with open(file_path, 'r') as f:
                                relative_path = os.path.relpath(file_path, docs_dir)
                                design_docs[relative_path] = f.read()
            
            self.workspace["design_docs"].update(design_docs)
            print(f"\nDetailed Design Documents Complete\n")
            
            # Step 4: Coder implements the code
            print("\n--- Step 4: Coder implementing code ---")
            coder_result = self.coder.run(
                f"You are the Coder. Implement the code based on:\n\n"
                f"Requirements: {self.workspace['refined_requirements']}\n\n"
                f"Design Documents: The following design documents are available:\n"
                f"{', '.join(self.workspace['design_docs'].keys())}\n\n"
                "Read these documents using the read_code or read_file_section tool before implementation.\n\n"
                "Save each file using the save_code tool. For larger files, use save_code_part to split them into parts.\n"
                "Use the estimate_token_count tool to ensure your files don't exceed token limits.\n\n"
                "Focus on clean, efficient, and well-documented code.\n"
                "Follow the interface definitions exactly as specified in the design documents.\n\n"
                "Save implementation files in the 'src' directory.\n\n"
                "If you need any clarification about the requirements or design, use the request_clarification tool.\n\n"
                "You can use the following libraries in your code: os, os.path, re, datetime, json, math, sys, "
                "time, random, statistics, collections, itertools, typing, inspect, unicodedata, queue, stat."
            )
            
            # Process any clarification requests
            self.process_clarification_requests()
            
            # Update workspace with code files (read from disk)
            code_files = {}
            src_dir = os.path.join(workspace_dir, 'src')
            if os.path.exists(src_dir):
                for root, dirs, files in os.walk(src_dir):
                    for file in files:
                        if file.endswith('.py') and not file.startswith('test_'):
                            file_path = os.path.join(root, file)
                            with open(file_path, 'r') as f:
                                relative_path = os.path.relpath(file_path, workspace_dir)
                                code_files[relative_path] = f.read()
            
            self.workspace["code_files"] = code_files
            print(f"\nCode Implementation Complete\n")
            
            # Step 5: Test Writer creates tests
            print("\n--- Step 5: Test Writer creating tests ---")
            test_result = self.test_writer.run(
                f"You are the Test Writer. Create comprehensive tests for the code based on:\n\n"
                f"Requirements: {self.workspace['refined_requirements']}\n\n"
                f"Design Documents: The following design documents are available:\n"
                f"{', '.join(self.workspace['design_docs'].keys())}\n\n"
                f"Code Files: {list(self.workspace['code_files'].keys())}\n\n"
                "Read these documents and code files using the read_code or read_file_section tool before creating tests.\n\n"
                "Save each test file using the save_code tool. For larger files, use save_code_part to split them.\n"
                "Use the estimate_token_count tool to ensure your files don't exceed token limits.\n\n"
                "Use unittest or pytest framework.\n"
                "Make sure test file names start with 'test_'.\n"
                "Save test files in the 'tests' directory.\n"
                "Ensure you test all interfaces defined in the interface definitions document.\n\n"
                "If you need any clarification about the requirements, design, or code, use the request_clarification tool.\n\n"
                "You can use the following libraries in your code: os, os.path, re, datetime, json, math, sys, "
                "time, random, statistics, collections, itertools, typing, inspect, unicodedata, queue, stat, unittest, pytest."
            )
            
            # Process any clarification requests
            self.process_clarification_requests()
            
            # Update workspace with test files (read from disk)
            test_files = {}
            tests_dir = os.path.join(workspace_dir, 'tests')
            if os.path.exists(tests_dir):
                for root, dirs, files in os.walk(tests_dir):
                    for file in files:
                        if file.startswith('test_') and file.endswith('.py'):
                            file_path = os.path.join(root, file)
                            with open(file_path, 'r') as f:
                                relative_path = os.path.relpath(file_path, workspace_dir)
                                test_files[relative_path] = f.read()
            
            # Also check for test files in other directories
            for root, dirs, files in os.walk(workspace_dir):
                if 'docs' in root:  # Skip docs directory
                    continue
                for file in files:
                    if file.startswith('test_') and file.endswith('.py'):
                        file_path = os.path.join(root, file)
                        with open(file_path, 'r') as f:
                            relative_path = os.path.relpath(file_path, workspace_dir)
                            test_files[relative_path] = f.read()
            
            self.workspace["test_files"] = test_files
            print(f"\nTest Creation Complete\n")
            
            # Step 6: Reviewer reviews the code
            print("\n--- Step 6: Reviewer reviewing code ---")
            review_result = self.reviewer.run(
                f"You are the Code Reviewer. Review the code and tests based on:\n\n"
                f"Requirements: {self.workspace['refined_requirements']}\n\n"
                f"Design Documents: The following design documents are available:\n"
                f"{', '.join(self.workspace['design_docs'].keys())}\n\n"
                f"Code Files: {list(self.workspace['code_files'].keys())}\n\n"
                f"Test Files: {list(self.workspace['test_files'].keys())}\n\n"
                "Read these documents, code files, and test files using the read_code or read_file_section tool before reviewing.\n\n"
                "Provide detailed feedback on:\n"
                "1. Code quality and readability\n"
                "2. Potential bugs or issues\n"
                "3. Performance concerns\n"
                "4. Test coverage\n"
                "5. Adherence to requirements and design\n"
                "6. Conformance to interface definitions\n"
                "Run tests if needed to verify functionality.\n\n"
                "For minor issues, you can directly fix them using the patch_file or edit_file_section tools.\n\n"
                "If you need any clarification about the requirements, design, or implementation, use the request_clarification tool.\n\n"
                "You can use the following libraries in your code: os, os.path, re, datetime, json, math, sys, "
                "time, random, statistics, collections, itertools, typing, inspect, unicodedata, queue, stat."
            )
            
            # Process any clarification requests
            self.process_clarification_requests()
            
            self.workspace["review_comments"] = review_result
            
            # Save review comments to the workspace
            with open(os.path.join(workspace_dir, "review_comments.md"), 'w') as f:
                f.write(review_result)
                
            print(f"\nCode Review Complete\n")
            
            # Step 7: Iterate on feedback if needed
            if "issues" in review_result.lower() or "concerns" in review_result.lower():
                print("\n--- Step 7: Coder addressing review feedback ---")
                coder_update = self.coder.run(
                    f"You are the Coder. Address the review feedback:\n\n"
                    f"Review Comments: {self.workspace['review_comments']}\n\n"
                    "Update the code files as needed using the appropriate tools:\n"
                    "- For small changes, use patch_file or edit_file_section\n"
                    "- For larger changes, use save_code or save_code_part\n\n"
                    "Make sure your changes still conform to the interface definitions in the design documents.\n\n"
                    "If you need any clarification about the review comments, use the request_clarification tool.\n\n"
                    "You can use the following libraries in your code: os, os.path, re, datetime, json, math, sys, "
                    "time, random, statistics, collections, itertools, typing, inspect, unicodedata, queue, stat."
                )
                
                # Process any clarification requests
                self.process_clarification_requests()
                
                # Update workspace with revised code files
                for file_path in list(self.workspace["code_files"].keys()):
                    full_path = os.path.join(workspace_dir, file_path)
                    if os.path.exists(full_path):
                        with open(full_path, 'r') as f:
                            self.workspace["code_files"][file_path] = f.read()
                
                print(f"\nCode Updates Complete\n")
            
            # Step 8: Approver makes final decision
            print("\n--- Step 8: Approver making final decision ---")
            approval_result = self.approver.run(
                f"You are the Approver. Make a final decision on the code based on:\n\n"
                f"Requirements: {self.workspace['refined_requirements']}\n\n"
                f"Design Documents: The following design documents are available:\n"
                f"{', '.join(self.workspace['design_docs'].keys())}\n\n"
                f"Code Files: {list(self.workspace['code_files'].keys())}\n\n"
                f"Test Files: {list(self.workspace['test_files'].keys())}\n\n"
                f"Review Comments: {self.workspace['review_comments']}\n\n"
                "Read these documents, code files, and test files using the read_code or read_file_section tool if needed.\n\n"
                "Decide whether to:\n"
                "1. Approve the code as-is\n"
                "2. Approve with minor comments\n"
                "3. Request specific changes before approval\n"
                "Run tests and execute code if needed to verify functionality.\n\n"
                "If you need any final clarifications, use the request_clarification tool.\n\n"
                "You can use the following libraries in your code: os, os.path, re, datetime, json, math, sys, "
                "time, random, statistics, collections, itertools, typing, inspect, unicodedata, queue, stat."
            )
            
            # Process any clarification requests
            self.process_clarification_requests()
            
            self.workspace["approval_status"] = approval_result
            
            # Save approval status to the workspace
            with open(os.path.join(workspace_dir, "approval_status.md"), 'w') as f:
                f.write(approval_result)
                
            print(f"\nApproval Decision Complete\n")
            
            # Create a summary file
            summary = {
                "requirement": requirement,
                "workspace_dir": workspace_dir,
                "refined_requirements": self.workspace.get("refined_requirements", ""),
                "design_docs": list(self.workspace.get("design_docs", {}).keys()),
                "code_files": list(self.workspace.get("code_files", {}).keys()),
                "test_files": list(self.workspace.get("test_files", {}).keys()),
                "approval_status": self.workspace.get("approval_status", ""),
                "timestamp": datetime.datetime.now().isoformat()
            }
            
            with open(os.path.join(workspace_dir, "project_summary.json"), 'w') as f:
                json.dump(summary, f, indent=2)
            
            return self.workspace
            
        except Exception as e:
            logger.error(f"Error in development process: {str(e)}", exc_info=True)
            return {"error": str(e), "workspace": self.workspace}

def main():
    """Main function to run the code development team CLI."""
    parser = argparse.ArgumentParser(description="Code Development Team CLI")
    parser.add_argument("--model", type=str, help="Model ID to use (e.g., gpt-4, claude-3-opus-20240229)")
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
    
    print("Initializing Code Development Team...")
    team = CodeDevelopmentTeam(model_id=args.model, api_key=api_key, verbose=args.verbose)
    
    print("\nWelcome to the Code Development Team CLI!")
    print("This tool will guide you through the process of developing code with an AI team.")
    print("Type 'exit', 'quit', or Ctrl+D to exit.")
    
    try:
        while True:
            try:
                print("\nEnter your code development requirement (or 'exit' to quit):")
                requirement = input("> ")
                
                if requirement.lower() in ("exit", "quit"):
                    break
                    
                if not requirement.strip():
                    continue
                    
                result = team.develop_code(requirement)
                
                print("\n=== Code Development Complete ===")
                print(f"\nApproval Status: {result.get('approval_status', 'Unknown')}")
                print(f"\nWorkspace Directory: {result.get('workspace_dir', 'Unknown')}")
                
                print("\nDesign documents created:")
                for filename in result.get("design_docs", {}).keys():
                    print(f"- docs/{filename}")
                
                print("\nCode files created:")
                for filename in result.get("code_files", {}).keys():
                    print(f"- {filename}")
                
                print("\nTest files created:")
                for filename in result.get("test_files", {}).keys():
                    print(f"- {filename}")
                
                if result.get("clarifications"):
                    print("\nClarifications addressed during development:")
                    for i, clarification in enumerate(result.get("clarifications", [])):
                        print(f"- {i+1}. From {clarification['agent_name']}: {clarification['question']}")
                
            except KeyboardInterrupt:
                print("\nOperation cancelled.")
                continue
                
    except EOFError:
        pass
        
    finally:
        print("\nThank you for using the Code Development Team!")
        # Save command history
        readline.write_history_file(history_file)

if __name__ == "__main__":
    import time  # For timestamp in summary file
    main()
