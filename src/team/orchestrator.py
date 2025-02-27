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

from smolagents import CodeAgent, LiteLLMModel

from team.tools import (
    get_user_input, read_code, read_file_section, list_files, 
    request_clarification, estimate_token_count, save_code, 
    save_code_part, patch_file, edit_file_section, run_tests,
    execute_code, create_diagram, create_component_file,
    write_design_document, write_design_document_part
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
        
        return workspace_dir
        
    def create_team_agents(self):
        """Create the specialized agents for the code development team."""
        from team.agents.product_manager import create_product_manager
        from team.agents.architect import create_architect
        from team.agents.designer import create_designer
        from team.agents.coder import create_coder
        from team.agents.test_writer import create_test_writer
        from team.agents.reviewer import create_reviewer
        from team.agents.approver import create_approver
        
        # Create the specialized agents
        self.product_manager = create_product_manager(self.model, self.verbose)
        self.architect = create_architect(self.model, self.verbose)
        self.designer = create_designer(self.model, self.verbose)
        self.coder = create_coder(self.model, self.verbose)
        self.test_writer = create_test_writer(self.model, self.verbose)
        self.reviewer = create_reviewer(self.model, self.verbose)
        self.approver = create_approver(self.model, self.verbose)
        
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
