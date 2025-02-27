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
import readline  # For better command line editing
import json
import logging
import uuid
import datetime

try:
    from smolagents import LiteLLMModel
except ImportError:
    print("Error: smolagents package not found. Please install it with:")
    print("pip install smolagents[litellm]")
    sys.exit(1)

from team.orchestrator import CodeDevelopmentTeam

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
    main()
