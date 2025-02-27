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
            
        # Count lines of code for better feedback
        line_count = len(code.strip().split('\n'))
        return f"✅ Successfully saved {line_count} lines of code to {full_path}"
    except Exception as e:
        return f"❌ Error saving code: {str(e)}"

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

@tool
def get_development_guide() -> str:
    """
    Returns a step-by-step guide for implementing components properly.
    """
    return """
    PROPER DEVELOPMENT WORKFLOW:
    
    1. IMPLEMENT ONE COMPONENT AT A TIME:
       - First implement data models (e.g., User, Product, etc.)
       - Then implement individual components (e.g., Database, API, etc.)
       - Finally implement the main application
    
    2. FOR EACH COMPONENT:
       a. Save implementation to src/component_name.py using save_code
       b. Save tests to tests/test_component_name.py using save_code
       c. Run tests using run_tests
    
    3. EXAMPLE:
       ```python
       # Save models implementation
       save_code("src/models.py", \"\"\"
       class User:
           def __init__(self, name, email):
               self.name = name
               self.email = email
       \"\"\")
       
       # Save tests for models
       save_code("tests/test_models.py", \"\"\"
       import unittest
       from src.models import User
       
       class TestUser(unittest.TestCase):
           def test_user_init(self):
               user = User("John", "john@example.com")
               self.assertEqual(user.name, "John")
       \"\"\")
       
       # Run the tests
       run_tests("tests/test_models.py")
       ```
    """

@tool
def get_code_template(template_type: str) -> str:
    """
    Returns a template for different types of files.
    
    Args:
        template_type: Type of template ('model', 'component', 'test', 'agent')
    """
    templates = {
        "model": """from typing import List, Dict, Optional

class ModelName:
    def __init__(self, param1, param2):
        self.param1 = param1
        self.param2 = param2
""",
        "component": """from typing import List, Dict
from .models import ModelName

class ComponentName:
    def __init__(self):
        pass
        
    def main_method(self, param):
        # Implementation here
        pass
""",
        "test": """import unittest
from src.filename import ClassName

class TestClassName(unittest.TestCase):
    def setUp(self):
        # Setup code
        pass
        
    def test_method_name(self):
        # Test implementation
        self.assertEqual(expected, actual)
""",
        "agent": """from smolagents import CodeAgent, tool
from typing import List, Dict

@tool
def custom_tool(param: str) -> str:
    \"\"\"Tool description\"\"\"
    # Implementation
    return result

class CustomAgent(CodeAgent):
    def __init__(self, model):
        super().__init__(
            tools=[custom_tool],
            model=model,
            name="custom_agent",
            description="Agent description"
        )
"""
    }
    
    if template_type in templates:
        return f"Template for {template_type}:\n\n{templates[template_type]}"
    else:
        return f"Available templates: {', '.join(templates.keys())}"

@tool
def get_response_template(task_type: str) -> str:
    """
    Returns a template for formatting your response for different development tasks.
    
    Args:
        task_type: Type of task ('implement_class', 'implement_api', 'implement_agent', 'fix_bug')
    """
    templates = {
        "implement_class": """
# First, I'll implement the [ClassName] class
save_code("src/[filename].py", \"\"\"
from typing import List, Dict

class [ClassName]:
    def __init__(self, param1, param2):
        self.param1 = param1
        self.param2 = param2
        
    def method_name(self, arg):
        # Implementation
        return result
\"\"\")

# Now I'll create tests for the [ClassName] class
save_code("tests/test_[filename].py", \"\"\"
import unittest
from src.[filename] import [ClassName]

class Test[ClassName](unittest.TestCase):
    def test_method_name(self):
        obj = [ClassName](param1_value, param2_value)
        result = obj.method_name(arg_value)
        self.assertEqual(result, expected_value)
\"\"\")

# Let's run the tests to verify our implementation
run_tests("tests/test_[filename].py")
""",
        
        "implement_api": """
# First, I'll implement the API client
save_code("src/api_client.py", \"\"\"
import json
import urllib.request
from typing import Dict, Any

class ApiClient:
    def __init__(self, base_url: str):
        self.base_url = base_url
        
    def get_data(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        # Build URL with parameters
        query_string = "&".join([f"{k}={v}" for k, v in params.items()])
        url = f"{self.base_url}/{endpoint}?{query_string}"
        
        # Make request
        with urllib.request.urlopen(url) as response:
            return json.loads(response.read().decode())
\"\"\")

# Now I'll create tests for the API client
save_code("tests/test_api_client.py", \"\"\"
import unittest
from unittest.mock import patch, MagicMock
from src.api_client import ApiClient

class TestApiClient(unittest.TestCase):
    @patch('urllib.request.urlopen')
    def test_get_data(self, mock_urlopen):
        # Setup mock response
        mock_response = MagicMock()
        mock_response.read.return_value = b'{"key": "value"}'
        mock_urlopen.return_value.__enter__.return_value = mock_response
        
        # Test the API client
        client = ApiClient("https://api.example.com")
        result = client.get_data("endpoint", {"param": "value"})
        
        # Verify results
        self.assertEqual(result["key"], "value")
        
        # Verify the correct URL was called
        mock_urlopen.assert_called_with("https://api.example.com/endpoint?param=value")
\"\"\")

# Let's run the tests
run_tests("tests/test_api_client.py")
""",
        
        "implement_agent": """
# First, I'll implement the agent class
save_code("src/custom_agent.py", \"\"\"
from smolagents import CodeAgent, tool
from typing import List, Dict

@tool
def custom_tool(param: str) -> str:
    \"\"\"Tool description\"\"\"
    # Implementation
    return f"Processed: {param}"

class CustomAgent(CodeAgent):
    def __init__(self, model):
        super().__init__(
            tools=[custom_tool],
            model=model,
            name="custom_agent",
            description="Agent description"
        )
        
    def process_task(self, task: str) -> str:
        # Custom processing logic
        return self.run(task)
\"\"\")

# Now I'll create tests for the agent
save_code("tests/test_custom_agent.py", \"\"\"
import unittest
from unittest.mock import MagicMock
from src.custom_agent import CustomAgent, custom_tool

class TestCustomAgent(unittest.TestCase):
    def test_custom_tool(self):
        result = custom_tool("test")
        self.assertEqual(result, "Processed: test")
        
    def test_agent_initialization(self):
        mock_model = MagicMock()
        agent = CustomAgent(mock_model)
        self.assertEqual(agent.name, "custom_agent")
\"\"\")

# Let's run the tests
run_tests("tests/test_custom_agent.py")
""",
        
        "fix_bug": """
# First, I'll read the file with the bug
bug_file = read_code("src/buggy_file.py")
print(f"Examining the buggy file: {bug_file}")

# Now I'll fix the bug
save_code("src/buggy_file.py", \"\"\"
# Fixed implementation:
from typing import List

def fixed_function(param):
    # Bug was here: [explain the bug]
    # Fixed by: [explain the fix]
    return correct_result
\"\"\")

# Let's run the tests to verify the fix
run_tests("tests/test_buggy_file.py")
"""
    }
    
    if task_type in templates:
        return f"Template for {task_type}:\n\n{templates[task_type]}"
    else:
        return f"Available templates: {', '.join(templates.keys())}"

@tool
def review_code_before_saving(filename: str, code: str) -> str:
    """
    Reviews code for common issues before saving it to a file.
    
    Args:
        filename: Name of the file to save
        code: Code content to review
    """
    issues = []
    
    # Check for empty methods/functions
    if "def " in code and "pass" in code:
        issues.append("⚠️ Contains empty methods with 'pass'. Consider implementing them.")
    
    # Check for missing imports
    if "import " not in code and ("class " in code or "def " in code):
        issues.append("⚠️ Missing imports. Consider adding necessary imports.")
    
    # Check for missing docstrings
    if "class " in code and '"""' not in code:
        issues.append("⚠️ Missing docstrings for classes/methods.")
    
    # Check for hardcoded values without constants
    if ("http://" in code or "https://" in code) and "BASE_URL" not in code:
        issues.append("⚠️ Consider using constants for URLs instead of hardcoding them.")
    
    # Check for test file issues
    if filename.startswith("tests/") and "unittest" in code:
        if "if __name__ == '__main__':" not in code:
            issues.append("⚠️ Missing 'if __name__ == '__main__': unittest.main()' in test file.")
    
    if issues:
        return "Code Review Issues:\n" + "\n".join(issues) + "\n\nConsider fixing these issues before saving."
    else:
        return "✅ Code looks good! You can save it using save_code."

@tool
def visualize_project_structure() -> str:
    """
    Returns a visualization of the current project structure.
    """
    workspace_dir = os.environ.get("CURRENT_WORKSPACE_DIR", "workspace/default")
    
    result = ["PROJECT STRUCTURE:"]
    
    for root, dirs, files in os.walk(workspace_dir):
        # Skip hidden directories and files
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        files = [f for f in files if not f.startswith('.')]
        
        level = root.replace(workspace_dir, '').count(os.sep)
        indent = ' ' * 4 * level
        rel_path = os.path.relpath(root, workspace_dir)
        
        if rel_path != '.':
            result.append(f"{indent}📁 {os.path.basename(root)}/")
        
        sub_indent = ' ' * 4 * (level + 1)
        for file in files:
            result.append(f"{sub_indent}📄 {file}")
    
    return "\n".join(result)

def initialize_project_structure():
    """Create the basic project structure."""
    workspace_dir = os.environ.get("CURRENT_WORKSPACE_DIR", "workspace/default")
    
    # Create directories
    for directory in ["src", "tests"]:
        os.makedirs(os.path.join(workspace_dir, directory), exist_ok=True)
    
    # Create __init__.py files
    for directory in ["src", "tests"]:
        with open(os.path.join(workspace_dir, directory, "__init__.py"), "w") as f:
            f.write("# Initialize package\n")
    
    return "Project structure initialized with src/ and tests/ directories"
