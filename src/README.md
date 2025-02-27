# Multi-Agent CLI System

This is a command-line interface for interacting with a multi-agent system built using SmolaGents. The system consists of a supervisor agent that coordinates multiple specialized agents to solve complex tasks.

## Installation

1. Install the required packages:

```bash
pip install -r requirements.txt
```

2. Make sure you have an API key for the model provider or AWS credentials for Bedrock.

## Usage

Run the CLI with:

```bash
python multi_agent_cli.py [options]
```

### Options

- `--model MODEL`: Specify the model ID to use (default: "gpt-3.5-turbo" or Bedrock model if AWS credentials are available)
- `--api-key API_KEY`: API key for the model provider
- `--verbose`: Enable verbose output

### Environment Variables

The CLI supports the following environment variables:

- `OPENAI_API_KEY`: API key for OpenAI models
- `ANTHROPIC_API_KEY`: API key for Anthropic models
- `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`: Credentials for AWS Bedrock (default region: us-east-1)

### Example Commands

Once the CLI is running, you can interact with the multi-agent system:

```
> What's the weather in Paris?
> Calculate 345 * 678
> What's the current time?
> Summarize this text: [your text here]
> help
> exit
```

## Specialized Agents

The system includes the following specialized agents:

1. **Research Agent**: Performs web searches and gathers information from the internet
2. **Math Agent**: Performs mathematical calculations and solves math problems
3. **File Agent**: Reads from and writes to files on the system
4. **Utility Agent**: Provides system information and utility functions
5. **Text Agent**: Processes and analyzes text, including summarization

The supervisor agent automatically delegates tasks to the appropriate specialized agent(s) based on the user's query.
