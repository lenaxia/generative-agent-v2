"""
Code Development Team Tools

This module contains all the tools used by the code development team agents.
"""

import os
import sys
import re
import logging
import tempfile
import difflib
import glob
from typing import List, Dict, Any, Optional

try:
    from smolagents import tool
except ImportError:
    print("Error: smolagents package not found. Please install it with:")
    print("pip install smolagents[litellm]")
    sys.exit(1)

logger = logging.getLogger("code_development_team.tools")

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
        
        # If file doesn't exist at the exact path, try to find it
        if not os.path.exists(full_path):
            # Try to find the file in common directories
            found_path = find_file(filename, workspace_dir)
            if found_path:
                full_path = found_path
            else:
                return f"Error: File {filename} does not exist in workspace {workspace_dir}"
            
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
        
        # If file doesn't exist at the exact path, try to find it
        if not os.path.exists(full_path):
            # Try to find the file in common directories
            found_path = find_file(filename, workspace_dir)
            if found_path:
                full_path = found_path
            else:
                return f"Error: File {filename} does not exist in workspace {workspace_dir}"
            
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
        
        # If file doesn't exist at the exact path, try to find it
        if not os.path.exists(full_path):
            # Try to find the file in common directories
            found_path = find_file(filename, workspace_dir)
            if found_path:
                full_path = found_path
                logger.info(f"Found file at alternative location: {full_path}")
            else:
                return f"File {filename} does not exist in workspace {workspace_dir}"
        
        with open(full_path, 'r') as file:
            content = file.read()
        return f"Content of {full_path}:\n{content}"
    except Exception as e:
        return f"Error reading file: {str(e)}"

def find_file(filename, workspace_dir):
    """
    Find a file in the workspace directory based on a filename.
    
    Args:
        filename: Filename to search for
        workspace_dir: The workspace directory to search in
        
    Returns:
        The full path to the file if found, None otherwise
    """
    # First check common directories
    common_dirs = ['', 'docs', 'src', 'tests']
    for directory in common_dirs:
        path = os.path.join(workspace_dir, directory, filename)
        if os.path.exists(path):
            return path
    
    # If not found in common directories, do a more exhaustive search
    for root, dirs, files in os.walk(workspace_dir):
        if filename in files:
            return os.path.join(root, filename)
    
    # Try a glob pattern search for partial matches
    pattern = os.path.join(workspace_dir, '**', f'*{filename}*')
    matches = glob.glob(pattern, recursive=True)
    if matches:
        return matches[0]
        
    return None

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
        
        # If file doesn't exist at the exact path, try to find it
        if not os.path.exists(full_path):
            # Try to find the file in common directories
            found_path = find_file(filename, workspace_dir)
            if found_path:
                full_path = found_path
                logger.info(f"Found file at alternative location: {full_path}")
            else:
                return f"File {filename} does not exist in workspace {workspace_dir}"
            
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
        
        # If test file doesn't exist at the exact path, try to find it
        if not os.path.exists(test_file_path):
            found_path = find_file(test_file, workspace_dir)
            if found_path:
                test_file_path = found_path
                logger.info(f"Found test file at alternative location: {test_file_path}")
            else:
                return f"Test file {test_file} does not exist in workspace {workspace_dir}"
        
        # Handle code file if provided
        code_file_path = None
        if code_file:
            code_file_path = os.path.join(workspace_dir, code_file)
            if not os.path.exists(code_file_path):
                found_path = find_file(code_file, workspace_dir)
                if found_path:
                    code_file_path = found_path
                    logger.info(f"Found code file at alternative location: {code_file_path}")
                else:
                    return f"Code file {code_file} does not exist in workspace {workspace_dir}"
        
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
        
        # If file doesn't exist at the exact path, try to find it
        if not os.path.exists(full_path):
            found_path = find_file(code_file, workspace_dir)
            if found_path:
                full_path = found_path
                logger.info(f"Found code file at alternative location: {full_path}")
            else:
                return f"Code file {code_file} does not exist in workspace {workspace_dir}"
        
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
