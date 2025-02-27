"""
Code Development Team Orchestrator

This module contains the main orchestrator class that manages the team of agents
and coordinates the code development process.
"""

import os
import sys
import logging
import datetime
import uuid
import json
import glob

from smolagents import CodeAgent, LiteLLMModel

from team.tools import (
    get_user_input, read_code, read_file_section, list_files, 
    request_clarification, estimate_token_count, save_code, 
    save_code_part, patch_file, edit_file_section, run_tests,
    execute_code, create_diagram, create_component_file,
    write_design_document, write_design_document_part,
    get_development_guide, get_code_template, get_response_template,
    review_code_before_saving, visualize_project_structure,
    initialize_project_structure
)

logger = logging.getLogger("code_development_team.orchestrator")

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
        
        # Set up tool implementations
        self._setup_tool_implementations()
        
        # Create the team agents
        self.create_team_agents()
        
        logger.info(f"Code Development Team initialized with model: {model_kwargs.get('model_id')}")
        
    def _setup_tool_implementations(self):
        """Set up the implementations for the tools."""
        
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
        
        # Initialize the project structure
        initialize_project_structure()
        
        return workspace_dir
        
    def create_team_agents(self):
        """Create the specialized agents for the code development team."""
        from team.agents.product_manager import create_product_manager
        from team.agents.system_designer import create_system_designer
        from team.agents.developer import create_developer
        from team.agents.quality_assurance import create_quality_assurance
        
        # Create the specialized agents
        self.product_manager = create_product_manager(self.model, self.verbose)
        self.system_designer = create_system_designer(self.model, self.verbose)
        self.developer = create_developer(self.model, self.verbose)
        self.quality_assurance = create_quality_assurance(self.model, self.verbose)
        
        # Create the team list
        self.team_agents = [
            self.product_manager,
            self.system_designer,
            self.developer,
            self.quality_assurance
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
    
    def find_file(self, partial_path, workspace_dir):
        """
        Find a file in the workspace directory based on a partial path.
        
        Args:
            partial_path: Partial path or filename to search for
            workspace_dir: The workspace directory to search in
            
        Returns:
            The full path to the file if found, None otherwise
        """
        # First try the exact path
        full_path = os.path.join(workspace_dir, partial_path)
        if os.path.exists(full_path):
            return full_path
            
        # If not found, try to find the file by name in common directories
        filename = os.path.basename(partial_path)
        
        # Search in common directories
        for search_dir in ['', 'docs', 'src', 'tests']:
            search_path = os.path.join(workspace_dir, search_dir, filename)
            if os.path.exists(search_path):
                return search_path
                
        # If still not found, do a more exhaustive search
        for root, dirs, files in os.walk(workspace_dir):
            if filename in files:
                return os.path.join(root, filename)
                
        # Try a glob pattern search for partial matches
        pattern = os.path.join(workspace_dir, '**', f'*{filename}*')
        matches = glob.glob(pattern, recursive=True)
        if matches:
            return matches[0]
            
        return None
    
    def develop_code(self, requirement: str) -> dict:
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
            
            # Step 2: System Designer creates both high-level and detailed design
            print("\n--- Step 2: System Designer creating system design ---")
            design_result = self.system_designer.run(
                f"You are the System Designer. Based on these requirements:\n\n{self.workspace['refined_requirements']}\n\n"
                "Create a comprehensive design that includes:\n"
                "1. High-level system architecture\n"
                "2. Key components and their interactions\n"
                "3. Detailed interface definitions with method signatures\n"
                "4. Data structure definitions with types\n"
                "5. Component interaction diagrams\n\n"
                "Save your high-level design as 'docs/high_level_design.md' using the save_code tool.\n"
                "Save your detailed design as 'docs/detailed_design.md'.\n"
                "Create interface definitions in 'docs/interface_definitions.md'.\n"
                "For each major component, create a separate component design document.\n\n"
                "Create diagrams using the create_diagram tool with PlantUML or Mermaid syntax.\n\n"
                "For longer documents, use save_code_part or write_design_document_part to split them.\n"
                "Use the estimate_token_count tool to ensure your documents don't exceed token limits.\n\n"
                "If you need any clarification about the requirements, use the request_clarification tool.\n\n"
                "You can use the following libraries in your code: os, os.path, re, datetime, json, math, sys, "
                "time, random, statistics, collections, itertools, typing, inspect, unicodedata, queue, stat."
            )
            
            # Process any clarification requests
            self.process_clarification_requests()
            
            # Update workspace with design documents
            design_docs = {}
            docs_dir = os.path.join(workspace_dir, 'docs')
            if os.path.exists(docs_dir):
                for root, dirs, files in os.walk(docs_dir):
                    for file in files:
                        if file.endswith('.md'):
                            file_path = os.path.join(root, file)
                            with open(file_path, 'r') as f:
                                relative_path = os.path.relpath(file_path, workspace_dir)
                                design_docs[relative_path] = f.read()
            
            self.workspace["design_docs"] = design_docs
            print(f"\nSystem Design Complete\n")
            
            # Step 3: Developer implements code and tests
            print("\n--- Step 3: Developer implementing code and tests ---")
            dev_result = self.developer.run(
                f"You are the Developer. Based on the requirements and design:\n\n"
                f"Requirements: {self.workspace['refined_requirements']}\n\n"
                f"Design Documents: The following design documents are available:\n"
                f"{', '.join(self.workspace['design_docs'].keys())}\n\n"
                "Your task is to:\n"
                "1. Read the design documents using read_code or read_file_section\n"
                "2. Implement the code according to the design specifications\n"
                "3. Create comprehensive tests for your implementation\n\n"
                "IMPORTANT: DO NOT execute code directly. Instead, use save_code to save implementations to files.\n\n"
                "Save implementation files in the 'src' directory.\n"
                "Save test files in the 'tests' directory with names starting with 'test_'.\n\n"
                "For each component, first implement the code, then immediately create tests for it.\n"
                "Run tests as you go to verify your implementation.\n\n"
                "Use save_code or save_code_part to save your files.\n"
                "Use the estimate_token_count tool to ensure your files don't exceed token limits.\n\n"
                "If you need any clarification about the requirements or design, use the request_clarification tool.\n\n"
                "You can use the following libraries in your code: os, os.path, re, datetime, json, math, sys, "
                "time, random, statistics, collections, itertools, typing, inspect, unicodedata, queue, stat, unittest, pytest.\n\n"
                "CORRECT FORMAT EXAMPLE:\n"
                "```python\n"
                "# Implementing the User class\n"
                "save_code(\"src/models.py\", \"\"\"\n"
                "from typing import List\n"
                "\n"
                "class User:\n"
                "    def __init__(self, name, email):\n"
                "        self.name = name\n"
                "        self.email = email\n"
                "\"\"\")\n"
                "\n"
                "# Creating tests for User\n"
                "save_code(\"tests/test_models.py\", \"\"\"\n"
                "import unittest\n"
                "from src.models import User\n"
                "\n"
                "class TestUser(unittest.TestCase):\n"
                "    def test_user_init(self):\n"
                "        user = User(\"John\", \"john@example.com\")\n"
                "        self.assertEqual(user.name, \"John\")\n"
                "\"\"\")\n"
                "\n"
                "# Running the tests\n"
                "run_tests(\"tests/test_models.py\")\n"
                "```"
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
            print(f"\nCode Implementation and Tests Complete\n")
            
            # Step 4: Quality Assurance reviews and approves
            print("\n--- Step 4: Quality Assurance reviewing and approving ---")
            qa_result = self.quality_assurance.run(
                f"You are the Quality Assurance engineer. Review the code and tests based on:\n\n"
                f"Requirements: {self.workspace['refined_requirements']}\n\n"
                f"Design Documents: The following design documents are available:\n"
                f"{', '.join(self.workspace['design_docs'].keys())}\n\n"
                f"Code Files: {list(self.workspace['code_files'].keys())}\n\n"
                f"Test Files: {list(self.workspace['test_files'].keys())}\n\n"
                "Your task is to:\n"
                "1. Read the documents, code files, and test files using read_code or read_file_section\n"
                "2. Review the code for quality, bugs, and adherence to requirements and design\n"
                "3. Run tests to verify functionality\n"
                "4. Fix minor issues directly using patch_file or edit_file_section\n"
                "5. Make a final approval decision\n\n"
                "Provide detailed feedback on:\n"
                "- Code quality and readability\n"
                "- Potential bugs or issues\n"
                "- Test coverage and quality\n"
                "- Adherence to requirements and design\n\n"
                "Then make one of these decisions:\n"
                "1. Approve the code as-is\n"
                "2. Approve with minor comments\n"
                "3. Request specific changes before approval\n\n"
                "If you need any clarification, use the request_clarification tool.\n\n"
                "You can use the following libraries in your code: os, os.path, re, datetime, json, math, sys, "
                "time, random, statistics, collections, itertools, typing, inspect, unicodedata, queue, stat."
            )
            
            # Process any clarification requests
            self.process_clarification_requests()
            
            # Check if QA found issues that need to be addressed
            if "issues" in qa_result.lower() or "concerns" in qa_result.lower() or "changes required" in qa_result.lower():
                print("\n--- Step 5: Developer addressing QA feedback ---")
                dev_update = self.developer.run(
                    f"You are the Developer. Address the QA feedback:\n\n"
                    f"QA Review: {qa_result}\n\n"
                    "Update the code files as needed using the appropriate tools:\n"
                    "- For small changes, use patch_file or edit_file_section\n"
                    "- For larger changes, use save_code or save_code_part\n\n"
                    "Make sure your changes still conform to the interface definitions in the design documents.\n"
                    "Run tests to verify your changes fix the issues.\n\n"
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
                
                # Final approval after changes
                print("\n--- Step 6: Final QA approval ---")
                final_approval = self.quality_assurance.run(
                    f"You are the Quality Assurance engineer. The developer has addressed your feedback.\n\n"
                    f"Original Review: {qa_result}\n\n"
                    "Review the updated code and make a final approval decision.\n"
                    "Run tests to verify the changes have fixed the issues.\n\n"
                    "Provide your final approval status and any remaining comments.\n\n"
                    "You can use the following libraries in your code: os, os.path, re, datetime, json, math, sys, "
                    "time, random, statistics, collections, itertools, typing, inspect, unicodedata, queue, stat."
                )
                
                self.workspace["review_comments"] = qa_result
                self.workspace["approval_status"] = final_approval
                
                # Save review and approval to the workspace
                with open(os.path.join(workspace_dir, "review_comments.md"), 'w') as f:
                    f.write(qa_result)
                with open(os.path.join(workspace_dir, "approval_status.md"), 'w') as f:
                    f.write(final_approval)
            else:
                # No issues found, use QA result as both review and approval
                self.workspace["review_comments"] = qa_result
                self.workspace["approval_status"] = qa_result
                
                # Save review and approval to the workspace
                with open(os.path.join(workspace_dir, "review_comments.md"), 'w') as f:
                    f.write(qa_result)
                with open(os.path.join(workspace_dir, "approval_status.md"), 'w') as f:
                    f.write(qa_result)
            
            print(f"\nQuality Assurance Complete\n")
            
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
