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
        
        # Add pre-execution hook to the model to check for code execution
        if hasattr(self.model, 'pre_execution_hook'):
            self.model.pre_execution_hook = self._pre_execution_hook
        
        # Set up tool implementations
        self._setup_tool_implementations()
        
        # Create the team agents
        self.create_team_agents()
        
        logger.info(f"Code Development Team initialized with model: {model_kwargs.get('model_id')}")
    
    def _pre_execution_hook(self, code: str) -> bool:
        """
        Check if code is trying to define classes or large code blocks.
        
        Args:
            code: The code to check
            
        Returns:
            True if the code should be executed, False otherwise
        """
        # Check if code is defining classes or large implementations
        if (code.strip().startswith("class ") or 
            len(code.strip().split("\n")) > 10 or
            "def __init__" in code):
            
            logger.warning("Attempting to execute code that should be saved to a file.")
            logger.warning("Please use save_code('src/filename.py', '''your code''') instead.")
            return False
        return True
        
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
        
        # Add step callbacks to track file saving
        for agent in self.team_agents:
            if hasattr(agent, 'step_callbacks'):
                agent.step_callbacks.append(self._check_file_saving)
    
    def _check_file_saving(self, memory_step, agent):
        """
        Check if save_code was called in this step and provide reminders if needed.
        
        Args:
            memory_step: The memory step
            agent: The agent
            
        Returns:
            A reminder message if needed, None otherwise
        """
        # Initialize saved_files attribute if it doesn't exist
        if not hasattr(agent, 'saved_files'):
            agent.saved_files = set()
            
        # Check if save_code was called in this step
        if hasattr(memory_step, 'action') and "save_code" in memory_step.action:
            # Extract filename from the action
            import re
            match = re.search(r'save_code\([\'"]([^\'"]+)[\'"]', memory_step.action)
            if match:
                filename = match.group(1)
                agent.saved_files.add(filename)
        
        # If we've done several steps without saving files, remind the agent
        if hasattr(memory_step, 'step_number') and memory_step.step_number > 3 and not agent.saved_files:
            return "REMINDER: You should be saving your code to files using the save_code tool, not executing it directly."
        
        return None
    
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
                "Save your high-level design document using write_design_document and detailed component designs using create_component_file."
            )
            self.workspace["design"] = design_result
            print(f"\nSystem Design:\n{design_result}\n")
            
            # Process any clarification requests
            self.process_clarification_requests()
            
            # Step 3: Developer implements the code
            print("\n--- Step 3: Developer implementing code ---")
            dev_result = self.developer.run(
                f"You are the Developer. Based on these requirements and design:\n\n"
                f"Requirements:\n{self.workspace['refined_requirements']}\n\n"
                f"Design:\n{self.workspace['design']}\n\n"
                "Implement the code for this system. Make sure to:\n"
                "1. Create all necessary files in the src/ directory\n"
                "2. Write comprehensive tests in the tests/ directory\n"
                "3. Ensure the code follows best practices\n"
                "4. Run tests to verify your implementation\n\n"
                "Use the save_code tool to save your implementation and test files."
            )
            self.workspace["implementation"] = dev_result
            print(f"\nImplementation:\n{dev_result}\n")
            
            # Process any clarification requests
            self.process_clarification_requests()
            
            # Step 4: Quality Assurance reviews the code
            print("\n--- Step 4: Quality Assurance reviewing code ---")
            qa_result = self.quality_assurance.run(
                f"You are the Quality Assurance reviewer. Review the code that has been implemented:\n\n"
                f"Requirements:\n{self.workspace['refined_requirements']}\n\n"
                f"Design:\n{self.workspace['design']}\n\n"
                f"Implementation:\n{self.workspace['implementation']}\n\n"
                "Perform a thorough code review by:\n"
                "1. Reading all code files using read_code\n"
                "2. Running tests using run_tests\n"
                "3. Identifying any issues or bugs\n"
                "4. Fixing critical issues using patch_file or edit_file_section\n"
                "5. Providing a final approval decision\n\n"
                "Your review should focus on correctness, adherence to requirements, code quality, and test coverage."
            )
            self.workspace["review"] = qa_result
            print(f"\nQuality Assurance Review:\n{qa_result}\n")
            
            # Process any clarification requests
            self.process_clarification_requests()
            
            # Extract approval status from QA review
            if "approved" in qa_result.lower():
                self.workspace["approval_status"] = "Approved"
            elif "conditionally approved" in qa_result.lower():
                self.workspace["approval_status"] = "Conditionally Approved"
            elif "rejected" in qa_result.lower() or "not approved" in qa_result.lower():
                self.workspace["approval_status"] = "Rejected"
            else:
                self.workspace["approval_status"] = "Review Completed"
            
            # Collect all files created during the process
            self._collect_workspace_files()
            
            # Return the workspace with all artifacts
            return self.workspace
            
        except Exception as e:
            logger.error(f"Error during code development: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            
            self.workspace["error"] = str(e)
            self.workspace["approval_status"] = "Error"
            
            return self.workspace
    
    def _collect_workspace_files(self):
        """Collect all files created in the workspace."""
        workspace_dir = self.workspace["workspace_dir"]
        
        # Collect design documents
        docs_dir = os.path.join(workspace_dir, "docs")
        if os.path.exists(docs_dir):
            for file in os.listdir(docs_dir):
                if file.endswith(".md") or file.endswith(".puml") or file.endswith(".mmd"):
                    file_path = os.path.join(docs_dir, file)
                    with open(file_path, 'r') as f:
                        self.workspace["design_docs"][file] = f.read()
        
        # Collect code files
        src_dir = os.path.join(workspace_dir, "src")
        if os.path.exists(src_dir):
            for root, dirs, files in os.walk(src_dir):
                for file in files:
                    if file.endswith(".py"):
                        rel_path = os.path.relpath(os.path.join(root, file), workspace_dir)
                        file_path = os.path.join(root, file)
                        with open(file_path, 'r') as f:
                            self.workspace["code_files"][rel_path] = f.read()
        
        # Collect test files
        tests_dir = os.path.join(workspace_dir, "tests")
        if os.path.exists(tests_dir):
            for root, dirs, files in os.walk(tests_dir):
                for file in files:
                    if file.endswith(".py"):
                        rel_path = os.path.relpath(os.path.join(root, file), workspace_dir)
                        file_path = os.path.join(root, file)
                        with open(file_path, 'r') as f:
                            self.workspace["test_files"][rel_path] = f.read()
